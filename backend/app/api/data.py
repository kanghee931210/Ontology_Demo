from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import List, Optional
from sqlalchemy.orm import Session
from pydantic import BaseModel
import pandas as pd
import numpy as np
import io
import logging
import traceback
import asyncio
import re
from datetime import datetime
from app.models import Dataset, DatasetListResponse, DataRow, DataRowsResponse, Category
from app.database import get_db, DatasetDB, DataRowDB, CategoryDB, DocumentChunkDB
from app.services.llm_service import get_llm_service

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

def convert_to_serializable(value):
    """pandas/numpy 타입을 JSON 직렬화 가능한 Python 기본 타입으로 변환"""
    if pd.isna(value):
        return ''
    if isinstance(value, (np.integer, np.int64, np.int32)):
        return int(value)
    if isinstance(value, (np.floating, np.float64, np.float32)):
        return float(value) if not np.isnan(value) else ''
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, (np.ndarray, list)):
        return [convert_to_serializable(v) for v in value]
    if isinstance(value, dict):
        return {k: convert_to_serializable(v) for k, v in value.items()}
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    return str(value) if value is not None else ''

def db_to_dataset(db_dataset: DatasetDB) -> Dataset:
    """DB 모델을 Pydantic 모델로 변환"""
    return Dataset(
        id=db_dataset.id,
        name=db_dataset.name,
        filename=db_dataset.filename,
        file_type=db_dataset.file_type,
        row_count=db_dataset.row_count,
        column_count=db_dataset.column_count,
        columns=db_dataset.columns if db_dataset.columns else [],
        created_at=db_dataset.created_at
    )

def db_to_data_row(db_row: DataRowDB) -> DataRow:
    """DB 모델을 Pydantic 모델로 변환"""
    return DataRow(
        id=db_row.id,
        dataset_id=db_row.dataset_id,
        row_index=db_row.row_index,
        data=db_row.data if db_row.data else {},
        created_at=db_row.created_at
    )

@router.post("/upload", response_model=Dataset)
async def upload_data(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """CSV 또는 Excel 파일을 업로드하여 데이터셋 생성"""
    logger.info(f"파일 업로드 시작: {file.filename}")
    try:
        # 파일 타입 확인
        filename = file.filename.lower()
        logger.info(f"파일명: {filename}")
        if filename.endswith('.csv'):
            file_type = 'csv'
        elif filename.endswith(('.xlsx', '.xls')):
            file_type = 'excel'
        else:
            raise HTTPException(
                status_code=400, 
                detail="지원하지 않는 파일 형식입니다. CSV 또는 Excel 파일만 업로드 가능합니다."
            )
        
        # 파일 내용 읽기
        contents = await file.read()
        
        # pandas로 파싱
        if file_type == 'csv':
            # 여러 인코딩 시도 (한국어 파일 지원)
            encodings = ['utf-8', 'cp949', 'euc-kr', 'latin-1', 'iso-8859-1']
            df = None
            last_error = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(io.BytesIO(contents), encoding=encoding)
                    break
                except UnicodeDecodeError as e:
                    last_error = e
                    continue
                except Exception as e:
                    last_error = e
                    continue
            
            if df is None:
                # 모든 인코딩 실패 시, encoding_errors='replace'로 시도
                try:
                    df = pd.read_csv(io.BytesIO(contents), encoding='utf-8', encoding_errors='replace')
                except Exception as e:
                    logger.error(f"최종 CSV 파싱 실패: {str(e)}")
                    raise HTTPException(
                        status_code=400,
                        detail=f"CSV 파일 인코딩을 감지할 수 없습니다. UTF-8, CP949, EUC-KR 인코딩을 지원합니다. 오류: {str(e)}"
                    )
        else:  # excel
            try:
                df = pd.read_excel(io.BytesIO(contents))
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Excel 파일을 읽을 수 없습니다. 파일이 손상되었거나 지원하지 않는 형식일 수 있습니다. 오류: {str(e)}"
                )
        
        # NaN 값을 빈 문자열로 변환
        df = df.fillna('')
        logger.info(f"데이터 파싱 완료: {len(df)}행 x {len(df.columns)}열")
        
        # 컬럼명을 문자열로 변환
        columns_list = [str(col) for col in df.columns.tolist()]
        logger.info(f"컬럼 목록: {columns_list}")
        
        # 데이터셋 정보 저장
        dataset_name = name or file.filename.rsplit('.', 1)[0]
        logger.info(f"데이터셋명: {dataset_name}")
        
        db_dataset = DatasetDB(
            name=dataset_name,
            filename=file.filename,
            file_type=file_type,
            row_count=len(df),
            column_count=len(df.columns),
            columns=columns_list,
            created_at=datetime.now()
        )
        db.add(db_dataset)
        db.commit()
        db.refresh(db_dataset)
        logger.info(f"데이터셋 DB 저장 완료: ID={db_dataset.id}")
        
        # 데이터 행 저장 (배치로 처리하여 성능 향상)
        rows_to_add = []
        for idx, row in df.iterrows():
            try:
                # 모든 값을 JSON 직렬화 가능한 타입으로 변환
                row_data = {str(k): convert_to_serializable(v) for k, v in row.to_dict().items()}
                
                db_row = DataRowDB(
                    dataset_id=db_dataset.id,
                    row_index=int(idx),
                    data=row_data,
                    created_at=datetime.now()
                )
                rows_to_add.append(db_row)
            except Exception as row_error:
                logger.error(f"행 {idx} 처리 중 오류: {str(row_error)}")
                logger.error(f"행 데이터: {row.to_dict()}")
                raise
        
        logger.info(f"행 데이터 변환 완료: {len(rows_to_add)}개")
        db.bulk_save_objects(rows_to_add)
        db.commit()
        logger.info(f"모든 데이터 저장 완료")
        
        return db_to_dataset(db_dataset)
    except pd.errors.EmptyDataError as e:
        logger.error(f"빈 파일 오류: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=400, detail="파일이 비어있거나 올바른 형식이 아닙니다.")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"파일 업로드 오류: {str(e)}")
        logger.error(f"오류 타입: {type(e).__name__}")
        logger.error(f"상세 트레이스백:\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"파일 업로드 중 오류 발생: {str(e)}")

@router.get("/", response_model=DatasetListResponse)
async def get_datasets(db: Session = Depends(get_db)):
    """모든 데이터셋 목록 조회"""
    datasets = db.query(DatasetDB).order_by(DatasetDB.created_at.desc()).all()
    return DatasetListResponse(datasets=[db_to_dataset(ds) for ds in datasets])

@router.get("/{dataset_id}", response_model=Dataset)
async def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    """특정 데이터셋 정보 조회"""
    dataset = db.query(DatasetDB).filter(DatasetDB.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return db_to_dataset(dataset)

@router.get("/{dataset_id}/rows", response_model=DataRowsResponse)
async def get_data_rows(
    dataset_id: int,
    page: int = 1,
    page_size: int = 100,
    db: Session = Depends(get_db)
):
    """데이터셋의 행 데이터 조회 (페이지네이션)"""
    dataset = db.query(DatasetDB).filter(DatasetDB.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    # 전체 행 수
    total_count = db.query(DataRowDB).filter(DataRowDB.dataset_id == dataset_id).count()
    
    # 페이지네이션
    offset = (page - 1) * page_size
    rows = db.query(DataRowDB).filter(
        DataRowDB.dataset_id == dataset_id
    ).order_by(DataRowDB.row_index).offset(offset).limit(page_size).all()
    
    return DataRowsResponse(
        dataset_id=dataset_id,
        columns=dataset.columns if dataset.columns else [],
        rows=[db_to_data_row(row) for row in rows],
        total_count=total_count,
        page=page,
        page_size=page_size
    )

@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    """데이터셋 삭제"""
    dataset = db.query(DatasetDB).filter(DatasetDB.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    # 관련 데이터 행 삭제
    db.query(DataRowDB).filter(DataRowDB.dataset_id == dataset_id).delete()
    
    # 데이터셋 삭제
    db.delete(dataset)
    db.commit()
    
    return {"message": "Dataset deleted successfully"}

# 분류 요청 모델
class ClassifyRowsRequest(BaseModel):
    dataset_id: int
    ontology_id: int
    source_column: str  # 분류할 텍스트가 있는 컬럼
    result_column: str = "분류_결과"  # 결과 저장할 컬럼명
    confidence_column: str = "분류_신뢰도"  # 신뢰도 저장할 컬럼명
    row_ids: Optional[List[int]] = None  # None이면 전체 행, 리스트면 선택된 행만
    batch_size: int = 5  # 동시 처리할 행 수

class ClassifyRowsResponse(BaseModel):
    success: bool
    total_processed: int
    message: str

@router.post("/classify-rows", response_model=ClassifyRowsResponse)
async def classify_rows(
    request: ClassifyRowsRequest,
    db: Session = Depends(get_db)
):
    """데크의 특정 행들을 온톨로지로 분류하여 결과 컬럼 추가"""
    logger.info(f"분류 요청: dataset_id={request.dataset_id}, ontology_id={request.ontology_id}")
    
    # 데이터셋 확인
    dataset = db.query(DatasetDB).filter(DatasetDB.id == request.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="데이터셋을 찾을 수 없습니다.")
    
    # 소스 컬럼 확인
    if request.source_column not in dataset.columns:
        raise HTTPException(status_code=400, detail=f"'{request.source_column}' 컬럼이 데이터셋에 존재하지 않습니다.")
    
    # 온톨로지의 카테고리 조회
    categories_db = db.query(CategoryDB).filter(CategoryDB.ontology_id == request.ontology_id).all()
    if not categories_db:
        raise HTTPException(status_code=400, detail="온톨로지에 카테고리가 없습니다.")
    
    categories = [
        Category(
            id=cat.id,
            ontology_id=cat.ontology_id,
            name=cat.name,
            description=cat.description,
            examples=cat.examples if cat.examples else []
        )
        for cat in categories_db
    ]
    logger.info(f"카테고리 수: {len(categories)}")
    
    # 분류할 행 조회
    if request.row_ids:
        rows = db.query(DataRowDB).filter(
            DataRowDB.dataset_id == request.dataset_id,
            DataRowDB.id.in_(request.row_ids)
        ).all()
    else:
        rows = db.query(DataRowDB).filter(
            DataRowDB.dataset_id == request.dataset_id
        ).all()
    
    if not rows:
        raise HTTPException(status_code=400, detail="분류할 행이 없습니다.")
    
    logger.info(f"분류할 행 수: {len(rows)}")
    
    # LLM 서비스
    llm_service = get_llm_service()
    
    # 배치 처리로 분류 수행
    total_processed = 0
    
    async def classify_single_row(row):
        """단일 행 분류"""
        try:
            text = str(row.data.get(request.source_column, "")).strip()
            if not text:
                return row, None, None
            
            result = await llm_service.classify_text(text, categories)
            return row, result.get("category", ""), result.get("confidence_score", 0)
        except Exception as e:
            logger.error(f"행 {row.id} 분류 실패: {str(e)}")
            return row, "분류실패", 0
    
    # 배치 단위로 비동기 처리
    for i in range(0, len(rows), request.batch_size):
        batch = rows[i:i + request.batch_size]
        tasks = [classify_single_row(row) for row in batch]
        results = await asyncio.gather(*tasks)
        
        # 결과 업데이트
        for row, category, confidence in results:
            if category is not None:
                # 기존 data에 결과 컬럼 추가
                updated_data = dict(row.data)
                updated_data[request.result_column] = category
                updated_data[request.confidence_column] = confidence
                row.data = updated_data
                total_processed += 1
        
        # 배치 커밋
        db.commit()
        logger.info(f"배치 완료: {i + len(batch)}/{len(rows)}")
    
    # 데이터셋 컬럼 정보 업데이트
    current_columns = list(dataset.columns) if dataset.columns else []
    if request.result_column not in current_columns:
        current_columns.append(request.result_column)
    if request.confidence_column not in current_columns:
        current_columns.append(request.confidence_column)
    dataset.columns = current_columns
    db.commit()
    
    logger.info(f"분류 완료: {total_processed}개 행 처리")
    
    return ClassifyRowsResponse(
        success=True,
        total_processed=total_processed,
        message=f"{total_processed}개 행이 분류되었습니다."
    )

@router.get("/{dataset_id}/classification-preview")
async def get_classification_preview(
    dataset_id: int,
    source_column: str,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """분류할 데이터 미리보기"""
    dataset = db.query(DatasetDB).filter(DatasetDB.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    rows = db.query(DataRowDB).filter(
        DataRowDB.dataset_id == dataset_id
    ).limit(limit).all()
    
    preview_data = []
    for row in rows:
        text = row.data.get(source_column, "") if row.data else ""
        preview_data.append({
            "id": row.id,
            "row_index": row.row_index,
            "text": str(text)[:200] + "..." if len(str(text)) > 200 else str(text)
        })
    
    return {"preview": preview_data, "total_rows": dataset.row_count}


# ============================================================
# RAG 문서 업로드 및 청크 분할 API
# ============================================================

def extract_text_from_pdf(contents: bytes) -> str:
    """PDF에서 텍스트 추출"""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=contents, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
        return text.strip()
    except ImportError:
        # PyMuPDF 없으면 pdfplumber 시도
        try:
            import pdfplumber
            with pdfplumber.open(io.BytesIO(contents)) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text.strip()
        except ImportError:
            raise HTTPException(
                status_code=500, 
                detail="PDF 처리를 위한 라이브러리가 설치되어 있지 않습니다. (PyMuPDF 또는 pdfplumber)"
            )

def extract_text_from_docx(contents: bytes) -> str:
    """DOCX에서 텍스트 추출"""
    try:
        from docx import Document
        doc = Document(io.BytesIO(contents))
        text = "\n".join([para.text for para in doc.paragraphs])
        return text.strip()
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="DOCX 처리를 위한 python-docx 라이브러리가 설치되어 있지 않습니다."
        )

def extract_text_from_txt(contents: bytes) -> str:
    """TXT에서 텍스트 추출 (여러 인코딩 시도)"""
    encodings = ['utf-8', 'cp949', 'euc-kr', 'latin-1']
    for encoding in encodings:
        try:
            return contents.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    return contents.decode('utf-8', errors='replace').strip()


@router.post("/upload-documents")
async def upload_documents(
    files: List[UploadFile] = File(...),
    name: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    RAG용 문서 업로드 (여러 파일 동시 업로드 가능)
    지원 형식: PDF, TXT, DOCX
    모든 문서 내용은 DATA 컬럼에 저장됨
    """
    logger.info(f"문서 업로드 시작: {len(files)}개 파일")
    
    if not files:
        raise HTTPException(status_code=400, detail="업로드할 파일이 없습니다.")
    
    # 데이터셋 생성
    dataset_name = name or f"RAG_문서_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    filenames = [f.filename for f in files]
    
    db_dataset = DatasetDB(
        name=dataset_name,
        filename=", ".join(filenames),
        file_type='document',  # 문서 타입으로 구분
        row_count=0,
        column_count=3,
        columns=["FILENAME", "DATA", "FILE_TYPE"],
        created_at=datetime.now()
    )
    db.add(db_dataset)
    db.commit()
    db.refresh(db_dataset)
    
    # 각 파일 처리
    rows_added = 0
    errors = []
    
    for idx, file in enumerate(files):
        try:
            filename = file.filename.lower()
            contents = await file.read()
            
            # 파일 타입별 텍스트 추출
            if filename.endswith('.pdf'):
                text = extract_text_from_pdf(contents)
                file_type = 'pdf'
            elif filename.endswith('.docx'):
                text = extract_text_from_docx(contents)
                file_type = 'docx'
            elif filename.endswith('.doc'):
                # .doc 파일은 추가 라이브러리 필요
                errors.append(f"{file.filename}: .doc 형식은 .docx로 변환 후 업로드해주세요.")
                continue
            elif filename.endswith('.txt'):
                text = extract_text_from_txt(contents)
                file_type = 'txt'
            elif filename.endswith('.md'):
                text = extract_text_from_txt(contents)
                file_type = 'markdown'
            else:
                errors.append(f"{file.filename}: 지원하지 않는 파일 형식입니다.")
                continue
            
            if not text.strip():
                errors.append(f"{file.filename}: 텍스트를 추출할 수 없습니다.")
                continue
            
            # DataRow로 저장
            db_row = DataRowDB(
                dataset_id=db_dataset.id,
                row_index=idx,
                data={
                    "FILENAME": file.filename,
                    "DATA": text,
                    "FILE_TYPE": file_type
                },
                created_at=datetime.now()
            )
            db.add(db_row)
            rows_added += 1
            
        except Exception as e:
            logger.error(f"파일 처리 오류 ({file.filename}): {str(e)}")
            errors.append(f"{file.filename}: {str(e)}")
    
    # 데이터셋 정보 업데이트
    db_dataset.row_count = rows_added
    db.commit()
    
    return {
        "success": True,
        "dataset_id": db_dataset.id,
        "dataset_name": dataset_name,
        "files_processed": rows_added,
        "total_files": len(files),
        "errors": errors if errors else None
    }


class ChunkConfig(BaseModel):
    dataset_id: int
    chunk_size: int = 500  # 청크 크기 (문자 수)
    chunk_overlap: int = 50  # 청크 간 오버랩
    separator: Optional[str] = None  # 커스텀 구분자 (기본: 문단)


class ChunkResult(BaseModel):
    success: bool
    total_chunks: int
    message: str


class RecursiveTextSplitter:
    """
    LangChain의 RecursiveCharacterTextSplitter 스타일 구현
    문맥을 최대한 유지하면서 텍스트를 청크로 분할
    """
    
    DEFAULT_SEPARATORS = [
        "\n\n\n",      # 섹션 구분
        "\n\n",        # 문단 구분
        "\n",          # 줄바꿈
        "。",          # 한국어/일본어 마침표
        ".",           # 영어 마침표
        "!",           # 느낌표
        "?",           # 물음표
        ";",           # 세미콜론
        ",",           # 쉼표
        " ",           # 공백
        ""             # 문자 단위 (최후의 수단)
    ]
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50, separators: List[str] = None):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or self.DEFAULT_SEPARATORS
    
    def split_text(self, text: str) -> List[dict]:
        """텍스트를 재귀적으로 청크로 분할"""
        chunks = self._split_text_recursive(text, self.separators)
        
        # 청크에 인덱스와 메타데이터 추가
        result = []
        for idx, chunk in enumerate(chunks):
            if chunk.strip():
                result.append({
                    "index": idx,
                    "content": chunk.strip(),
                    "char_count": len(chunk.strip())
                })
        return result
    
    def _split_text_recursive(self, text: str, separators: List[str]) -> List[str]:
        """재귀적으로 텍스트 분할"""
        final_chunks = []
        
        # 사용할 구분자 찾기
        separator = separators[-1]  # 기본값: 마지막 구분자 (빈 문자열)
        new_separators = []
        
        for i, sep in enumerate(separators):
            if sep == "":
                separator = sep
                break
            if sep in text:
                separator = sep
                new_separators = separators[i + 1:]
                break
        
        # 구분자로 텍스트 분할
        if separator:
            splits = text.split(separator)
        else:
            # 빈 문자열 구분자 = 문자 단위 분할
            splits = list(text)
        
        # 분할된 조각들을 청크로 병합
        good_splits = []
        current_doc = ""
        
        for split in splits:
            split_with_sep = split + separator if separator else split
            
            if len(split_with_sep) < self.chunk_size:
                # 작은 조각은 병합 대상
                good_splits.append(split_with_sep)
            else:
                # 큰 조각은 먼저 현재까지의 병합 처리
                if good_splits:
                    merged = self._merge_splits(good_splits, separator)
                    final_chunks.extend(merged)
                    good_splits = []
                
                # 큰 조각을 더 작은 구분자로 재귀 분할
                if new_separators:
                    recursive_chunks = self._split_text_recursive(split, new_separators)
                    final_chunks.extend(recursive_chunks)
                else:
                    # 더 이상 분할할 수 없으면 강제 분할
                    final_chunks.extend(self._force_split(split))
        
        # 남은 good_splits 처리
        if good_splits:
            merged = self._merge_splits(good_splits, separator)
            final_chunks.extend(merged)
        
        return final_chunks
    
    def _merge_splits(self, splits: List[str], separator: str) -> List[str]:
        """작은 조각들을 청크 크기에 맞게 병합"""
        docs = []
        current_doc = []
        current_len = 0
        
        for split in splits:
            split_len = len(split)
            
            # 현재 청크에 추가해도 크기 초과하지 않으면 추가
            if current_len + split_len <= self.chunk_size:
                current_doc.append(split)
                current_len += split_len
            else:
                # 현재 청크 완성
                if current_doc:
                    doc = "".join(current_doc)
                    if doc.strip():
                        docs.append(doc)
                
                # 오버랩 적용: 이전 청크의 끝 부분을 새 청크에 포함
                if self.chunk_overlap > 0 and current_doc:
                    overlap_text = "".join(current_doc)[-self.chunk_overlap:]
                    current_doc = [overlap_text, split] if overlap_text else [split]
                    current_len = len(overlap_text) + split_len
                else:
                    current_doc = [split]
                    current_len = split_len
        
        # 마지막 청크 추가
        if current_doc:
            doc = "".join(current_doc)
            if doc.strip():
                docs.append(doc)
        
        return docs
    
    def _force_split(self, text: str) -> List[str]:
        """강제로 문자 단위 분할 (최후의 수단)"""
        chunks = []
        for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
            chunk = text[i:i + self.chunk_size]
            if chunk.strip():
                chunks.append(chunk)
        return chunks


def split_text_into_chunks(text: str, chunk_size: int, chunk_overlap: int, separator: Optional[str] = None) -> List[dict]:
    """텍스트를 청크로 분할 (RecursiveCharacterTextSplitter 방식)"""
    
    if separator:
        # 커스텀 구분자가 지정된 경우 해당 구분자 우선 사용
        splitter = RecursiveTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=[separator] + RecursiveTextSplitter.DEFAULT_SEPARATORS
        )
    else:
        splitter = RecursiveTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
    
    return splitter.split_text(text)


@router.post("/chunk-documents", response_model=ChunkResult)
async def chunk_documents(
    config: ChunkConfig,
    db: Session = Depends(get_db)
):
    """
    데이터셋의 문서들을 청크로 분할 (RAG 구성)
    """
    logger.info(f"청크 분할 시작: dataset_id={config.dataset_id}")
    
    # 데이터셋 확인
    dataset = db.query(DatasetDB).filter(DatasetDB.id == config.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="데이터셋을 찾을 수 없습니다.")
    
    # 기존 청크 삭제
    db.query(DocumentChunkDB).filter(DocumentChunkDB.dataset_id == config.dataset_id).delete()
    db.commit()
    
    # 데이터 행 조회
    rows = db.query(DataRowDB).filter(DataRowDB.dataset_id == config.dataset_id).all()
    if not rows:
        raise HTTPException(status_code=400, detail="청크로 분할할 문서가 없습니다.")
    
    total_chunks = 0
    
    for row in rows:
        data = row.data or {}
        text = data.get("DATA", "")
        filename = data.get("FILENAME", f"row_{row.row_index}")
        
        if not text:
            continue
        
        # 텍스트를 청크로 분할
        chunks = split_text_into_chunks(
            text, 
            config.chunk_size, 
            config.chunk_overlap,
            config.separator
        )
        
        # 청크 저장
        for chunk in chunks:
            db_chunk = DocumentChunkDB(
                dataset_id=config.dataset_id,
                data_row_id=row.id,
                chunk_index=chunk["index"],
                content=chunk["content"],
                chunk_metadata={
                    "source_filename": filename,
                    "char_count": chunk["char_count"],
                    "original_row_index": row.row_index
                },
                created_at=datetime.now()
            )
            db.add(db_chunk)
            total_chunks += 1
    
    db.commit()
    logger.info(f"청크 분할 완료: {total_chunks}개 청크 생성")
    
    return ChunkResult(
        success=True,
        total_chunks=total_chunks,
        message=f"{len(rows)}개 문서에서 {total_chunks}개 청크가 생성되었습니다."
    )


@router.get("/{dataset_id}/chunks")
async def get_chunks(
    dataset_id: int,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db)
):
    """데이터셋의 청크 목록 조회"""
    total_count = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == dataset_id
    ).count()
    
    offset = (page - 1) * page_size
    chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == dataset_id
    ).order_by(DocumentChunkDB.data_row_id, DocumentChunkDB.chunk_index).offset(offset).limit(page_size).all()
    
    return {
        "dataset_id": dataset_id,
        "chunks": [
            {
                "id": chunk.id,
                "data_row_id": chunk.data_row_id,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
                "full_content": chunk.content,
                "enhanced_content": chunk.enhanced_content,
                "enhancement_metadata": chunk.enhancement_metadata,
                "metadata": chunk.chunk_metadata,
                "category_id": chunk.category_id,
                "category_name": chunk.category_name
            }
            for chunk in chunks
        ],
        "total_count": total_count,
        "page": page,
        "page_size": page_size
    }


@router.get("/{dataset_id}/chunk-stats")
async def get_chunk_stats(
    dataset_id: int,
    db: Session = Depends(get_db)
):
    """데이터셋의 청크 통계 조회"""
    chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == dataset_id
    ).all()
    
    if not chunks:
        return {
            "total_chunks": 0,
            "has_chunks": False,
            "avg_chunk_size": 0,
            "classified_count": 0
        }
    
    total_chars = sum(len(c.content) for c in chunks)
    classified = sum(1 for c in chunks if c.category_id)
    
    return {
        "total_chunks": len(chunks),
        "has_chunks": True,
        "avg_chunk_size": total_chars // len(chunks) if chunks else 0,
        "classified_count": classified,
        "classification_rate": round(classified / len(chunks) * 100, 1) if chunks else 0
    }


class ClassifyChunksRequest(BaseModel):
    dataset_id: int
    ontology_id: int
    batch_size: int = 5


@router.post("/classify-chunks")
async def classify_chunks(
    request: ClassifyChunksRequest,
    db: Session = Depends(get_db)
):
    """청크들을 온톨로지로 분류"""
    logger.info(f"청크 분류 시작: dataset_id={request.dataset_id}, ontology_id={request.ontology_id}")
    
    # 청크 조회
    chunks = db.query(DocumentChunkDB).filter(
        DocumentChunkDB.dataset_id == request.dataset_id,
        DocumentChunkDB.category_id == None  # 아직 분류되지 않은 것만
    ).all()
    
    if not chunks:
        return {"success": True, "classified": 0, "message": "분류할 청크가 없습니다."}
    
    # 카테고리 조회
    categories_db = db.query(CategoryDB).filter(CategoryDB.ontology_id == request.ontology_id).all()
    if not categories_db:
        raise HTTPException(status_code=400, detail="온톨로지에 카테고리가 없습니다.")
    
    categories = [
        Category(
            id=cat.id,
            ontology_id=cat.ontology_id,
            name=cat.name,
            description=cat.description,
            examples=cat.examples if cat.examples else []
        )
        for cat in categories_db
    ]
    
    llm_service = get_llm_service()
    classified_count = 0
    
    async def classify_single_chunk(chunk):
        try:
            result = await llm_service.classify_text(chunk.content, categories)
            return chunk, result.get("category", ""), result.get("confidence_score", 0)
        except Exception as e:
            logger.error(f"청크 {chunk.id} 분류 실패: {str(e)}")
            return chunk, None, 0
    
    # 배치 처리
    for i in range(0, len(chunks), request.batch_size):
        batch = chunks[i:i + request.batch_size]
        tasks = [classify_single_chunk(chunk) for chunk in batch]
        results = await asyncio.gather(*tasks)
        
        for chunk, category_name, confidence in results:
            if category_name:
                # 카테고리 ID 찾기
                cat = next((c for c in categories_db if c.name == category_name), None)
                chunk.category_id = cat.id if cat else None
                chunk.category_name = category_name
                classified_count += 1
        
        db.commit()
        logger.info(f"청크 분류 진행: {i + len(batch)}/{len(chunks)}")
    
    return {
        "success": True,
        "classified": classified_count,
        "total": len(chunks),
        "message": f"{classified_count}개 청크가 분류되었습니다."
    }
