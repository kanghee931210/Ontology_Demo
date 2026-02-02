from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models import LLMConfig, LLMConfigUpdate, ModelInfo, ModelsListResponse, ModelType
from app.services.llm_service import get_llm_service
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()
llm_service = get_llm_service()

@router.get("/models", response_model=ModelsListResponse)
async def get_available_models(api_key: Optional[str] = Query(None)):
    """사용 가능한 Gemini 모델 목록 조회"""
    try:
        # API 키는 쿼리 파라미터 또는 환경 변수에서 가져옴
        key = api_key or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise HTTPException(status_code=400, detail="GOOGLE_API_KEY가 설정되지 않았습니다.")
        
        genai.configure(api_key=key)
        models = []
        
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                # 모델명에서 models/ 접두사 제거
                model_name = m.name.replace("models/", "") if m.name.startswith("models/") else m.name
                models.append(ModelInfo(
                    name=model_name,
                    description=m.description if hasattr(m, 'description') else None
                ))
        
        return ModelsListResponse(models=models)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"모델 목록 조회 실패: {str(e)}")

@router.get("/", response_model=LLMConfig)
async def get_llm_config():
    """현재 LLM 설정 조회"""
    config = llm_service._current_config or llm_service._load_config_from_env()
    # .env 파일의 키를 기본값으로 사용
    if not config.google_api_key:
        config.google_api_key = os.getenv("GOOGLE_API_KEY")
    if not config.openai_api_key:
        config.openai_api_key = os.getenv("OPENAI_API_KEY")
    
    # API 키는 보안을 위해 마스킹하여 반환
    config_dict = config.dict()
    if config_dict.get("google_api_key"):
        config_dict["google_api_key"] = config_dict["google_api_key"][:8] + "..." if len(config_dict["google_api_key"]) > 8 else "***"
    if config_dict.get("openai_api_key"):
        config_dict["openai_api_key"] = config_dict["openai_api_key"][:8] + "..." if len(config_dict["openai_api_key"]) > 8 else "***"
    return LLMConfig(**config_dict)

@router.put("/", response_model=LLMConfig)
async def update_llm_config(config_update: LLMConfigUpdate):
    """LLM 설정 업데이트"""
    current_config = llm_service._current_config or llm_service._load_config_from_env()
    
    # API 키 처리: 빈 문자열이거나 None이면 .env 파일의 값을 사용
    google_key = config_update.google_api_key
    if not google_key or google_key.strip() == "":
        google_key = os.getenv("GOOGLE_API_KEY") or current_config.google_api_key
    
    openai_key = config_update.openai_api_key
    if not openai_key or openai_key.strip() == "":
        openai_key = os.getenv("OPENAI_API_KEY") or current_config.openai_api_key
    
    # 모델명 처리: 모델명이 업데이트되지 않으면 현재 값 유지
    gemini_model = config_update.gemini_model
    if not gemini_model:
        gemini_model = current_config.gemini_model or "gemini-2.5-flash-lite"
    
    openai_model = config_update.openai_model
    if not openai_model:
        openai_model = current_config.openai_model or "gpt-3.5-turbo"
    
    # 업데이트할 필드만 병합
    updated_config = LLMConfig(
        model_type=config_update.model_type or current_config.model_type,
        google_api_key=google_key or current_config.google_api_key,
        openai_api_key=openai_key or current_config.openai_api_key,
        openai_model=openai_model,
        gemini_model=gemini_model
    )
    
    # 설정 업데이트 (LLM 인스턴스 재생성)
    llm_service.update_config(updated_config)
    
    # 응답에서는 API 키 마스킹
    response_config = updated_config.dict()
    if response_config.get("google_api_key"):
        response_config["google_api_key"] = response_config["google_api_key"][:8] + "..." if len(response_config["google_api_key"]) > 8 else "***"
    if response_config.get("openai_api_key"):
        response_config["openai_api_key"] = response_config["openai_api_key"][:8] + "..." if len(response_config["openai_api_key"]) > 8 else "***"
    
    return LLMConfig(**response_config)

@router.post("/test")
async def test_llm_config():
    """LLM 설정 테스트"""
    try:
        llm = llm_service._get_llm()
        # 간단한 테스트 프롬프트
        from langchain_core.prompts import ChatPromptTemplate
        prompt = ChatPromptTemplate.from_messages([
            ("human", "안녕하세요. 간단히 인사해주세요.")
        ])
        chain = prompt | llm
        response = await chain.ainvoke({})
        return {
            "success": True,
            "message": "LLM 연결 성공",
            "response": response.content[:100] if response.content else ""
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM 테스트 실패: {str(e)}")
