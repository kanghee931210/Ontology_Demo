import os
from typing import List, Optional, Union
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.language_models import BaseChatModel
from app.models import Category, ModelType, LLMConfig
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

# tiktoken을 사용한 정확한 토큰 계산 (선택적)
try:
    import tiktoken
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False

# Gemini 가격 정보 (USD per 1M tokens) - 2024년 기준 추정치
GEMINI_PRICING = {
    "gemini-2.5-flash-lite": {"input": 0.075, "output": 0.30},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-pro": {"input": 0.50, "output": 1.50},
    "default": {"input": 0.075, "output": 0.30}
}

# OpenAI 가격 정보 (USD per 1M tokens)
OPENAI_PRICING = {
    "gpt-4o": {"input": 5.0, "output": 15.0},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0},
    "gpt-4": {"input": 30.0, "output": 60.0},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "default": {"input": 0.50, "output": 1.50}
}

# 싱글톤 인스턴스
_llm_service_instance: Optional['LLMAgentService'] = None

def get_llm_service() -> 'LLMAgentService':
    """LLM 서비스 싱글톤 인스턴스 반환"""
    global _llm_service_instance
    if _llm_service_instance is None:
        _llm_service_instance = LLMAgentService()
    return _llm_service_instance

class LLMAgentService:
    def __init__(self):
        self._llm: Optional[BaseChatModel] = None
        self._current_config: Optional[LLMConfig] = None
    
    def _estimate_tokens(self, text: str, model_name: Optional[str] = None) -> int:
        """텍스트의 토큰 수를 정확하게 계산합니다"""
        if not text:
            return 0
        
        # LangChain LLM 객체의 get_num_tokens 메서드 사용 시도
        if self._llm and hasattr(self._llm, 'get_num_tokens'):
            try:
                return self._llm.get_num_tokens(text)
            except:
                pass
        
        # tiktoken 사용 (OpenAI 모델의 경우)
        if TIKTOKEN_AVAILABLE and model_name:
            try:
                # 모델명에 따라 적절한 인코딩 선택
                if "gpt-4" in model_name.lower() or "gpt-4o" in model_name.lower():
                    encoding = tiktoken.encoding_for_model("gpt-4")
                elif "gpt-3.5" in model_name.lower():
                    encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
                else:
                    encoding = tiktoken.get_encoding("cl100k_base")  # 기본 인코딩
                return len(encoding.encode(text))
            except:
                pass
        
        # Gemini 모델의 경우 대략적인 추정 (Gemini는 1토큰 ≈ 4자)
        # 하지만 더 정확하게 하기 위해 한국어는 약간 더 많은 토큰 사용
        # 한국어 문자 비율 확인
        korean_chars = sum(1 for c in text if '\uAC00' <= c <= '\uD7A3')
        total_chars = len(text)
        korean_ratio = korean_chars / total_chars if total_chars > 0 else 0
        
        # 한국어가 많으면 토큰 비율이 더 높음 (약 1토큰 = 2-3자)
        if korean_ratio > 0.5:
            return max(1, int(total_chars / 2.5))
        else:
            return max(1, int(total_chars / 4))
    
    def _calculate_cost(self, model_type: str, model_name: str, input_tokens: int, output_tokens: int) -> float:
        """예상 비용을 계산합니다 (USD)"""
        if model_type == "gemini":
            pricing = GEMINI_PRICING.get(model_name, GEMINI_PRICING["default"])
        else:
            pricing = OPENAI_PRICING.get(model_name, OPENAI_PRICING["default"])
        
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        return input_cost + output_cost
    
    def _log_usage(self, operation: str, input_text: str, output_text: str, success: bool = True, error_message: str = None, additional_context: Optional[str] = None):
        """API 사용량을 로그에 기록합니다"""
        try:
            from app.database import SessionLocal, APIUsageLogDB
            
            config = self._current_config or self._load_config_from_env()
            model_type = "gemini" if config.model_type == ModelType.GEMINI else "openai"
            model_name = config.gemini_model if model_type == "gemini" else config.openai_model
            
            # 전체 입력 텍스트 계산 (추가 컨텍스트 포함)
            full_input_text = input_text
            if additional_context:
                full_input_text = f"{input_text}\n\n{additional_context}"
            
            input_tokens = self._estimate_tokens(full_input_text, model_name)
            output_tokens = self._estimate_tokens(output_text, model_name) if output_text else 0
            estimated_cost = self._calculate_cost(model_type, model_name, input_tokens, output_tokens)
            
            db = SessionLocal()
            try:
                log_entry = APIUsageLogDB(
                    model_type=model_type,
                    model_name=model_name,
                    operation=operation,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    estimated_cost=estimated_cost,
                    success=1 if success else 0,
                    error_message=error_message,
                    created_at=datetime.now()
                )
                db.add(log_entry)
                db.commit()
            finally:
                db.close()
        except Exception as e:
            # 로깅 실패해도 메인 기능에 영향 없도록
            print(f"Usage logging failed: {e}")
    
    def _load_config_from_env(self) -> LLMConfig:
        """환경 변수에서 설정을 로드합니다."""
        model_type_str = os.getenv("LLM_MODEL_TYPE", "gemini").lower()
        model_type = ModelType.GEMINI if model_type_str == "gemini" else ModelType.OPENAI
        
        return LLMConfig(
            model_type=model_type,
            google_api_key=os.getenv("GOOGLE_API_KEY") or None,
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            openai_model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
        )
    
    def update_config(self, config: LLMConfig):
        """설정을 업데이트하고 LLM 인스턴스를 재생성합니다."""
        self._current_config = config
        self._llm = None  # 기존 인스턴스 무효화
    
    def _get_llm(self) -> BaseChatModel:
        """현재 설정에 따라 LLM을 지연 초기화합니다. 설정이 변경되면 실시간으로 반영됩니다."""
        # 설정이 변경되었는지 확인 (환경 변수 또는 현재 설정과 비교)
        current_env_config = self._load_config_from_env()
        
        # 현재 설정이 없거나 환경 변수와 다르면 재생성
        if self._llm is None or self._current_config is None or self._config_changed(current_env_config):
            config = self._current_config or current_env_config
            
            if config.model_type == ModelType.GEMINI:
                api_key = config.google_api_key or os.getenv("GOOGLE_API_KEY")
                if not api_key:
                    raise ValueError("GOOGLE_API_KEY is required for Gemini model")
                
                # 모델명에서 models/ 접두사 제거 (있는 경우)
                model_name = config.gemini_model or "gemini-2.5-flash-lite"
                if model_name.startswith("models/"):
                    model_name = model_name.replace("models/", "")
                
                self._llm = ChatGoogleGenerativeAI(
                    model=model_name,
                    google_api_key=api_key,
                    temperature=0.3,
                    convert_system_message_to_human=True
                )
            else:  # OPENAI
                api_key = config.openai_api_key or os.getenv("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError("OPENAI_API_KEY is required for OpenAI model")
                self._llm = ChatOpenAI(
                    model=config.openai_model or "gpt-3.5-turbo",
                    api_key=api_key,
                    temperature=0.3
                )
            
            self._current_config = config
        
        return self._llm
    
    def _config_changed(self, env_config: LLMConfig) -> bool:
        """환경 변수 설정이 현재 설정과 다른지 확인"""
        if self._current_config is None:
            return True
        
        return (
            self._current_config.model_type != env_config.model_type or
            self._current_config.gemini_model != env_config.gemini_model or
            self._current_config.openai_model != env_config.openai_model or
            self._current_config.google_api_key != env_config.google_api_key or
            self._current_config.openai_api_key != env_config.openai_api_key
        )
    
    async def classify_text(self, text: str, categories: List[Category]) -> dict:
        """
        CS 데이터를 주어진 카테고리 중 하나로 분류합니다. (Agent 스타일)
        """
        llm = self._get_llm()
        category_names = [cat.name for cat in categories]
        category_info = []
        for cat in categories:
            info = f"- {cat.name}"
            if cat.description:
                info += f": {cat.description}"
            if cat.examples:
                info += f"\n  예시: {', '.join(cat.examples[:3])}"
            category_info.append(info)
        
        category_list = "\n".join(category_info)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 CS(고객 서비스) 문의를 카테고리로 분류하는 전문가입니다.
주어진 카테고리 중에서 가장 적절한 하나를 선택하세요.

카테고리 목록:
{category_list}

분류 규칙:
1. 문의 내용을 정확히 분석하여 가장 적합한 카테고리를 선택하세요
2. 여러 카테고리가 관련될 수 있지만, 가장 주요한 하나만 선택하세요
3. 선택한 카테고리명을 정확히 사용하세요 (대소문자 구분)

응답은 반드시 JSON 형식으로 다음 구조를 따라야 합니다:
{{
    "category": "선택한 카테고리명",
    "confidence_score": 85
}}

confidence_score는 0~100 사이의 정수로, 이 분류가 얼마나 정확하다고 생각하는지 나타냅니다.
- 90~100: 매우 확신함
- 70~89: 높은 확신
- 50~69: 보통 확신
- 30~49: 낮은 확신
- 0~29: 매우 낮은 확신"""),
            ("human", "다음 CS 문의를 분류해주세요:\n\n{text}")
        ])
        
        try:
            chain = prompt | llm
            response = await chain.ainvoke({
                "category_list": category_list,
                "text": text
            })
            
            # 응답에서 JSON 추출
            content = response.content
            # JSON 부분만 추출 (마크다운 코드 블록 제거)
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            classification = json.loads(content)
            
            # 카테고리명이 유효한지 확인
            classified_category = classification.get("category", "")
            if classified_category not in category_names:
                # 가장 유사한 카테고리 찾기
                classified_category = category_names[0] if category_names else ""
            
            # confidence_score 추출 및 검증 (0~100 범위)
            confidence_score = classification.get("confidence_score", 50)
            if not isinstance(confidence_score, int):
                try:
                    confidence_score = int(float(confidence_score))
                except:
                    confidence_score = 50
            # 0~100 범위로 제한
            confidence_score = max(0, min(100, confidence_score))
            
            # 전체 프롬프트 구성 (포맷된 메시지에서 가져오기)
            formatted_messages = prompt.format_messages(
                category_list=category_list,
                text=text
            )
            system_message = formatted_messages[0].content if hasattr(formatted_messages[0], 'content') else str(formatted_messages[0])
            user_message = formatted_messages[1].content if hasattr(formatted_messages[1], 'content') else str(formatted_messages[1])
            full_prompt = f"{system_message}\n\n{user_message}"
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage("classify", full_prompt, content)
            
            return {
                "category": classified_category,
                "confidence": confidence_score / 100.0,  # 0.0~1.0 범위로 변환 (기존 호환성)
                "confidence_score": confidence_score  # 0~100 범위의 점수
            }
        except Exception as e:
            self._log_usage("classify", text, "", success=False, error_message=str(e))
            raise Exception(f"LLM 분류 중 오류 발생: {str(e)}")
    
    async def generate_description(
        self, 
        category_name: str, 
        existing_description: Optional[str] = None,
        examples: Optional[List[Category]] = None
    ) -> str:
        """
        카테고리명에 대한 적절한 설명을 생성합니다.
        existing_description: 기존 설명이 있으면 개선/보완하여 작성
        examples: DB에서 가져온 다른 카테고리들의 예시 (few-shot learning용, 선택사항)
        """
        llm = self._get_llm()
        
        # Few-shot examples 구성 (있는 경우)
        few_shot_examples_text = ""
        if examples and len(examples) > 0:
            few_shot_examples_text = "\n\n다음은 참고용 예시입니다:\n\n"
            for ex_cat in examples[:3]:  # 최대 3개만 사용
                if ex_cat.description and ex_cat.examples and len(ex_cat.examples) > 0:
                    few_shot_examples_text += f"카테고리명: {ex_cat.name}\n"
                    few_shot_examples_text += f"설명: {ex_cat.description}\n"
                    few_shot_examples_text += f"예시: {', '.join(ex_cat.examples[:2])}\n\n"
        
        # 기존 설명이 있는지에 따라 프롬프트 분기
        if existing_description:
            system_message = """당신은 CS(고객 서비스) 카테고리 분류 전문가입니다.

기존 설명을 분석하여 더 명확하고 정확하게 개선하거나 보완한 설명문을 작성해주세요.

작성 규칙:
1. 기존 설명의 장점은 유지하세요
2. 부족한 부분을 보완하거나 더 명확하게 개선하세요
3. 카테고리명의 의미를 정확히 반영하세요
4. 1-2문장으로 간결하게 작성하세요 (최대 100자)
5. 한국어로 자연스럽게 작성하세요
6. 반드시 완전한 문장으로 작성하세요. "이 카테고리는...", "고객이...", "...에 대한 문의입니다" 형태로 주어를 포함한 완전한 문장이어야 합니다
7. "는 ~이다" 처럼 주어가 생략된 문장은 절대 안됩니다
8. 설명만 반환하세요 (카테고리명, 제목, 추가 설명 없이 순수 설명만)""" + few_shot_examples_text
            
            human_message = "다음 카테고리의 기존 설명을 개선하거나 보완해주세요:\n\n카테고리명: {category_name}\n기존 설명: {existing_description}"
        else:
            system_message = """당신은 CS(고객 서비스) 카테고리 분류 전문가입니다.

카테고리명을 분석하여 해당 카테고리에 속하는 CS 문의의 특징을 명확하고 간결하게 설명하는 설명문을 작성해주세요.

작성 규칙:
1. 카테고리명의 의미를 정확히 파악하세요
2. 이 카테고리에 속하는 CS 문의의 유형과 특징을 설명하세요
3. 1-2문장으로 간결하게 작성하세요 (최대 100자)
4. 한국어로 자연스럽게 작성하세요
5. 반드시 완전한 문장으로 작성하세요. 예시:
   - 좋은 예: "고객이 제품 환불을 요청하는 문의입니다"
   - 좋은 예: "배송 지연이나 배송 상태에 대해 문의하는 카테고리입니다"
   - 나쁜 예: "는 환불과 관련된 문의이다" (주어 생략됨)
   - 나쁜 예: "환불 관련" (문장이 아님)
6. "는 ~이다" 처럼 주어가 생략된 문장은 절대 안됩니다
7. 설명만 반환하세요 (카테고리명, 제목, 추가 설명 없이 순수 설명만)""" + few_shot_examples_text
            
            human_message = "다음 카테고리에 대한 설명을 작성해주세요:\n\n카테고리명: {category_name}"
        
        messages = [
            ("system", system_message),
            ("human", human_message)
        ]
        
        prompt = ChatPromptTemplate.from_messages(messages)
        
        try:
            if existing_description:
                chain = prompt | llm
                response = await chain.ainvoke({
                    "category_name": category_name,
                    "existing_description": existing_description
                })
            else:
                chain = prompt | llm
                response = await chain.ainvoke({"category_name": category_name})
            description = response.content.strip()
            
            # 불필요한 접두사 제거
            prefixes_to_remove = ["설명:", "카테고리명:", "답변:", "응답:"]
            for prefix in prefixes_to_remove:
                if description.startswith(prefix):
                    description = description[len(prefix):].strip()
                    break
            
            # 따옴표로 감싸진 경우 제거
            if description.startswith('"') and description.endswith('"'):
                description = description[1:-1].strip()
            if description.startswith("'") and description.endswith("'"):
                description = description[1:-1].strip()
            
            # 주어가 생략된 경우 보완 ("는 " 으로 시작하면 "이 카테고리는 "으로 보완)
            if description.startswith("는 "):
                description = "이 카테고리" + description
            
            # 전체 프롬프트 구성 (시스템 메시지 + 사용자 메시지)
            if existing_description:
                full_prompt = f"{system_message}\n\n{human_message.format(category_name=category_name, existing_description=existing_description)}"
            else:
                full_prompt = f"{system_message}\n\n{human_message.format(category_name=category_name)}"
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage("generate_description", full_prompt, description)
            
            return description
        except Exception as e:
            self._log_usage("generate_description", category_name, "", success=False, error_message=str(e))
            raise Exception(f"설명 생성 중 오류 발생: {str(e)}")
    
    async def generate_examples(
        self, 
        category_name: str, 
        description: Optional[str] = None,
        existing_examples: Optional[List[str]] = None
    ) -> List[str]:
        """
        카테고리에 대한 예시 문의를 생성합니다.
        existing_examples: 기존 예시가 있으면 이를 참고하여 유사하거나 보완된 예시 생성
        """
        llm = self._get_llm()
        
        context = f"카테고리명: {category_name}"
        if description:
            context += f"\n설명: {description}"
        
        # 기존 예시가 있는지에 따라 프롬프트 분기
        system_message = None
        human_message = None
        if existing_examples and len(existing_examples) > 0:
            existing_examples_text = "\n\n기존 예시 (반드시 참고하세요):\n" + "\n".join([f"- {ex}" for ex in existing_examples[:5]])
            system_message = """당신은 CS(고객 서비스) 문의 예시를 생성하는 전문가입니다.
기존 예시를 매우 면밀히 분석하여 동일한 억양, 스타일, 톤, 표현 방식을 완벽하게 모방한 새로운 예시를 3-5개 생성해주세요.

중요: 기존 예시의 다음 요소들을 정확히 분석하고 동일하게 반영해야 합니다:
1. **억양과 톤**: 공손함, 직접적임, 불만스러움, 긴급함 등의 감정 톤
2. **문체와 스타일**: 문장 길이, 문장 구조, 사용하는 어휘 수준
3. **표현 방식**: 존댓말/반말, 구어체/문어체, 간결함/상세함
4. **언어 패턴**: 반복되는 표현, 특정 문구 사용 방식
5. **상황 맥락**: 비슷한 상황이나 맥락을 다루는 방식

예시 작성 규칙:
1. 기존 예시의 억양과 스타일을 최대한 정확히 모방하세요
2. 기존 예시와 동일한 톤과 표현 방식을 사용하세요
3. 기존 예시의 문장 구조와 어휘 선택을 참고하세요
4. 기존 예시와 유사하지만 다른 구체적인 상황의 예시를 생성하세요
5. 각 예시는 한 문장으로 작성하세요
6. 한국어로 작성
7. JSON 배열 형식으로 반환: ["예시1", "예시2", "예시3"]"""
            
            human_message = """{context}{existing_examples_text}

위 기존 예시들을 매우 면밀히 분석하여, 동일한 억양, 스타일, 톤, 표현 방식을 완벽하게 모방한 새로운 CS 문의 예시를 생성해주세요.
기존 예시의 느낌을 강하게 참조하여, 마치 같은 고객이 다른 상황에서 작성한 것처럼 자연스럽게 만들어주세요."""
        else:
            system_message = """당신은 CS(고객 서비스) 문의 예시를 생성하는 전문가입니다.
주어진 카테고리에 속하는 실제 CS 문의 예시를 3-5개 생성해주세요.

예시 작성 규칙:
1. 실제 고객이 할 법한 자연스러운 문의 문장으로 작성
2. 각 예시는 한 문장으로 작성
3. 다양한 상황을 포함하세요
4. 한국어로 작성
5. JSON 배열 형식으로 반환: ["예시1", "예시2", "예시3"]"""
            
            human_message = "{context}\n\n위 카테고리에 속하는 CS 문의 예시를 생성해주세요."
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_message),
            ("human", human_message)
        ])
        
        try:
            chain = prompt | llm
            if existing_examples and len(existing_examples) > 0:
                existing_examples_text = "\n\n기존 예시 (반드시 참고하세요):\n" + "\n".join([f"- {ex}" for ex in existing_examples[:5]])
                response = await chain.ainvoke({
                    "context": context,
                    "existing_examples_text": existing_examples_text
                })
            else:
                response = await chain.ainvoke({"context": context})
            
            content = response.content.strip()
            # JSON 부분만 추출
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            examples = json.loads(content)
            result = examples[:5] if isinstance(examples, list) else []
            
            # 전체 프롬프트 구성
            if existing_examples and len(existing_examples) > 0:
                full_prompt = f"{system_message}\n\n{human_message.format(context=context, existing_examples_text=existing_examples_text)}"
            else:
                full_prompt = f"{system_message}\n\n{human_message.format(context=context, existing_examples_text='')}"
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage("generate_examples", full_prompt, content)
            
            return result
        except Exception as e:
            self._log_usage("generate_examples", category_name, "", success=False, error_message=str(e))
            raise Exception(f"예시 생성 중 오류 발생: {str(e)}")
    
    async def review_category(self, category: Category, all_categories: Optional[List[Category]] = None) -> dict:
        """
        카테고리의 분류 품질을 검토하고 개선 제안을 제공합니다.
        """
        llm = self._get_llm()
        
        # 카테고리 정보 구성
        category_info = f"카테고리명: {category.name}\n"
        if category.description:
            category_info += f"설명: {category.description}\n"
        else:
            category_info += "설명: 없음\n"
        
        if category.examples and len(category.examples) > 0:
            category_info += f"예시 개수: {len(category.examples)}개\n"
            category_info += f"예시: {', '.join(category.examples[:5])}\n"
        else:
            category_info += "예시: 없음\n"
        
        # 다른 카테고리들과의 비교 정보 (있는 경우)
        comparison_info = ""
        if all_categories and len(all_categories) > 1:
            avg_examples = sum(len(c.examples or []) for c in all_categories if c.id != category.id) / max(len(all_categories) - 1, 1)
            has_description_count = sum(1 for c in all_categories if c.id != category.id and c.description) / max(len(all_categories) - 1, 1)
            comparison_info = f"\n다른 카테고리들과 비교:\n"
            comparison_info += f"- 평균 예시 개수: {avg_examples:.1f}개\n"
            comparison_info += f"- 설명 보유율: {has_description_count * 100:.1f}%\n"
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 CS(고객 서비스) 카테고리 분류 시스템의 품질 검토 전문가입니다.
주어진 카테고리 정보를 분석하여 AI 분류 성능에 영향을 미치는 요소들을 평가하고 개선 제안을 제공해야 합니다.

검토 항목:
1. **카테고리명**: 명확하고 구분 가능한가?
2. **설명**: 충분히 상세하고 분류에 도움이 되는가?
3. **예시**: 다양한 상황을 포함하고 충분한 수량인가? (최소 3-5개 권장)
4. **일관성**: 다른 카테고리들과의 일관성은 어떤가?

평가 기준:
- 설명이 없으면 분류 정확도가 낮아질 수 있음
- 예시가 3개 미만이면 분류 성능이 저하될 수 있음
- 예시가 다양하지 않으면 특정 상황에서 오분류 가능
- 카테고리명이 모호하면 다른 카테고리와 혼동 가능

응답 형식 (JSON):
{{
    "overall_score": 0.0-1.0,  // 전체 점수 (1.0이 최고)
    "summary": "전체적인 평가 요약 (한국어)",
    "suggestions": [
        {{
            "type": "description|examples|name|general",
            "priority": "high|medium|low",
            "message": "문제점 설명 (한국어)",
            "recommendation": "구체적인 개선 제안 (한국어, 선택사항)"
        }}
    ]
}}"""),
            ("human", """다음 카테고리를 검토해주세요:

{category_info}{comparison_info}

위 카테고리가 AI 분류 시스템에서 잘 작동할 수 있도록 검토하고 개선 제안을 제공해주세요.""")
        ])
        
        try:
            chain = prompt | llm
            response = await chain.ainvoke({
                "category_info": category_info,
                "comparison_info": comparison_info
            })
            
            content = response.content.strip()
            # JSON 부분만 추출
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            review_result = json.loads(content)
            
            # 기본값 설정
            if "overall_score" not in review_result:
                review_result["overall_score"] = 0.5
            if "summary" not in review_result:
                review_result["summary"] = "검토 완료"
            if "suggestions" not in review_result:
                review_result["suggestions"] = []
            
            # 전체 프롬프트 구성 (포맷된 메시지에서 가져오기)
            formatted_messages = prompt.format_messages(
                category_info=category_info,
                comparison_info=comparison_info
            )
            system_msg = formatted_messages[0].content if hasattr(formatted_messages[0], 'content') else str(formatted_messages[0])
            human_msg = formatted_messages[1].content if hasattr(formatted_messages[1], 'content') else str(formatted_messages[1])
            full_prompt = f"{system_msg}\n\n{human_msg}"
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage("review_category", full_prompt, content)
            
            return review_result
        except Exception as e:
            self._log_usage("review_category", category.name, "", success=False, error_message=str(e))
            raise Exception(f"카테고리 검토 중 오류 발생: {str(e)}")
    
    async def review_all_categories(self, categories: List[Category]) -> dict:
        """
        모든 카테고리를 전체적으로 검토하여 전체적인 품질과 일관성을 평가합니다.
        """
        llm = self._get_llm()
        
        if not categories or len(categories) == 0:
            raise ValueError("검토할 카테고리가 없습니다.")
        
        # 모든 카테고리 정보 구성
        categories_info = []
        for idx, cat in enumerate(categories, 1):
            cat_info = f"{idx}. {cat.name}"
            if cat.description:
                cat_info += f"\n   설명: {cat.description}"
            else:
                cat_info += "\n   설명: 없음"
            
            if cat.examples and len(cat.examples) > 0:
                cat_info += f"\n   예시 ({len(cat.examples)}개): {', '.join(cat.examples[:3])}"
            else:
                cat_info += "\n   예시: 없음"
            categories_info.append(cat_info)
        
        all_categories_text = "\n\n".join(categories_info)
        
        # 통계 정보
        total_count = len(categories)
        with_description = sum(1 for c in categories if c.description)
        with_examples = sum(1 for c in categories if c.examples and len(c.examples) > 0)
        avg_examples = sum(len(c.examples or []) for c in categories) / total_count if total_count > 0 else 0
        
        stats_info = f"""
전체 카테고리 수: {total_count}개
설명 보유 카테고리: {with_description}개 ({with_description/total_count*100:.1f}%)
예시 보유 카테고리: {with_examples}개 ({with_examples/total_count*100:.1f}%)
평균 예시 개수: {avg_examples:.1f}개
"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 CS(고객 서비스) 카테고리 분류 시스템의 전체 품질 검토 전문가입니다.
주어진 모든 카테고리들을 전체적으로 분석하여 다음을 평가해야 합니다:

1. **전체적인 구조**: 카테고리들이 논리적으로 잘 구성되어 있는가?
2. **일관성**: 카테고리 간 설명, 예시의 일관성이 있는가?
3. **완성도**: 각 카테고리가 충분히 완성되어 있는가?
4. **중복성**: 중복되거나 겹치는 카테고리가 있는가?
5. **명확성**: 카테고리명이 명확하고 구분 가능한가?

응답 형식 (JSON):
{{
    "overall_score": 0.0-1.0,  // 전체 점수 (1.0이 최고)
    "summary": "전체적인 평가 요약 (한국어)",
    "suggestions": [
        {{
            "type": "structure|consistency|completeness|duplication|clarity|general",
            "priority": "high|medium|low",
            "message": "문제점 설명 (한국어)",
            "recommendation": "구체적인 개선 제안 (한국어, 선택사항)"
        }}
    ],
    "category_scores": {{
        "카테고리명1": 0.0-1.0,
        "카테고리명2": 0.0-1.0
    }}
}}"""),
            ("human", """다음 온톨로지의 모든 카테고리를 전체적으로 검토해주세요:

{stats_info}

카테고리 목록:
{all_categories_text}

위 카테고리들이 AI 분류 시스템에서 잘 작동할 수 있도록 전체적인 품질을 검토하고 개선 제안을 제공해주세요.""")
        ])
        
        try:
            chain = prompt | llm
            response = await chain.ainvoke({
                "stats_info": stats_info,
                "all_categories_text": all_categories_text
            })
            
            content = response.content.strip()
            # JSON 부분만 추출
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            review_result = json.loads(content)
            
            # 기본값 설정
            if "overall_score" not in review_result:
                review_result["overall_score"] = 0.5
            if "summary" not in review_result:
                review_result["summary"] = "검토 완료"
            if "suggestions" not in review_result:
                review_result["suggestions"] = []
            if "category_scores" not in review_result:
                review_result["category_scores"] = {}
            
            # 전체 프롬프트 구성 (포맷된 메시지에서 가져오기)
            formatted_messages = prompt.format_messages(
                stats_info=stats_info,
                all_categories_text=all_categories_text
            )
            system_msg = formatted_messages[0].content if hasattr(formatted_messages[0], 'content') else str(formatted_messages[0])
            human_msg = formatted_messages[1].content if hasattr(formatted_messages[1], 'content') else str(formatted_messages[1])
            full_prompt = f"{system_msg}\n\n{human_msg}"
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage("review_all", full_prompt, content)
            
            return review_result
        except Exception as e:
            self._log_usage("review_all", f"{len(categories)} categories", "", success=False, error_message=str(e))
            raise Exception(f"전체 카테고리 검토 중 오류 발생: {str(e)}")
    
    async def generate_response(self, prompt: str, operation: str = "generate_response", additional_context: Optional[str] = None) -> str:
        """
        일반적인 프롬프트에 대한 응답을 생성합니다.
        RAG 쿼리 등에서 사용됩니다.
        
        Args:
            prompt: 사용자 프롬프트
            operation: 작업 유형 (예: "rag_query", "generate_response")
            additional_context: 추가 컨텍스트 (검색된 문서 등) - 실제 프롬프트에 포함됨
        """
        llm = self._get_llm()
        
        # 전체 프롬프트 구성 (additional_context 포함)
        full_prompt = prompt
        if additional_context:
            full_prompt = f"{additional_context}\n\n{prompt}"
        
        try:
            response = await llm.ainvoke(full_prompt)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # 사용량 로깅 (전체 프롬프트 포함)
            self._log_usage(operation, full_prompt, content)
            
            return content
        except Exception as e:
            self._log_usage(operation, full_prompt, "", success=False, error_message=str(e))
            raise Exception(f"응답 생성 중 오류 발생: {str(e)}")
