<template>
  <div class="data-management">
    <div class="page-header">
      <h2>데크 (Deck)</h2>
      <p>CSV, Excel 또는 문서 파일을 업로드하여 데이터를 관리하세요</p>
    </div>

    <div class="content-container">
      <!-- 업로드 유형 탭 -->
      <div class="card upload-card">
        <div class="upload-tabs">
          <button 
            :class="['tab-btn', { active: uploadMode === 'data' }]"
            @click="uploadMode = 'data'"
          >
            📊 데이터 업로드
          </button>
          <button 
            :class="['tab-btn', { active: uploadMode === 'document' }]"
            @click="uploadMode = 'document'"
          >
            📄 RAG 문서 업로드
          </button>
        </div>
        
        <!-- 데이터 업로드 (CSV/Excel) -->
        <div v-if="uploadMode === 'data'" class="upload-section">
          <h3>데이터셋 업로드</h3>
          <div class="upload-area" @click="triggerFileInput" @dragover.prevent @drop.prevent="handleDrop">
            <input
              ref="fileInput"
              type="file"
              accept=".csv,.xlsx,.xls"
              @change="handleFileSelect"
              style="display: none"
            />
            <div v-if="!uploading" class="upload-content">
              <div class="upload-icon">📊</div>
              <p>파일을 드래그하거나 클릭하여 업로드</p>
              <p class="upload-hint">CSV 또는 Excel 파일만 지원됩니다</p>
            </div>
            <div v-else class="upload-content">
              <div class="upload-icon spinning">⏳</div>
              <p>업로드 중...</p>
            </div>
          </div>
          <div v-if="selectedFile" class="selected-file">
            <span>선택된 파일: {{ selectedFile.name }}</span>
            <input
              v-model="datasetName"
              type="text"
              placeholder="데이터셋 이름 (선택사항)"
              class="dataset-name-input"
            />
            <button @click="uploadFile" class="btn btn-primary" :disabled="uploading">
              업로드
            </button>
          </div>
        </div>
        
        <!-- RAG 문서 업로드 (PDF/TXT/DOCX) -->
        <div v-if="uploadMode === 'document'" class="upload-section">
          <h3>RAG용 문서 업로드</h3>
          <p class="section-desc">여러 문서를 한번에 업로드하여 RAG 데이터베이스를 구축하세요</p>
          <div class="upload-area" @click="triggerDocFileInput" @dragover.prevent @drop.prevent="handleDocDrop">
            <input
              ref="docFileInput"
              type="file"
              accept=".pdf,.txt,.docx,.md"
              multiple
              @change="handleDocFileSelect"
              style="display: none"
            />
            <div v-if="!uploadingDocs" class="upload-content">
              <div class="upload-icon">📄</div>
              <p>문서 파일을 드래그하거나 클릭하여 업로드</p>
              <p class="upload-hint">PDF, TXT, DOCX, MD 파일 지원 (여러 파일 가능)</p>
            </div>
            <div v-else class="upload-content">
              <div class="upload-icon spinning">⏳</div>
              <p>문서 처리 중...</p>
            </div>
          </div>
          <div v-if="selectedDocs.length > 0" class="selected-docs">
            <div class="docs-header">
              <span>선택된 파일: {{ selectedDocs.length }}개</span>
              <button @click="clearSelectedDocs" class="btn btn-small btn-secondary">초기화</button>
            </div>
            <div class="docs-list">
              <div v-for="(doc, idx) in selectedDocs" :key="idx" class="doc-item">
                <span class="doc-icon">{{ getDocIcon(doc.name) }}</span>
                <span class="doc-name">{{ doc.name }}</span>
                <span class="doc-size">{{ formatFileSize(doc.size) }}</span>
                <button @click="removeDoc(idx)" class="btn-remove">&times;</button>
              </div>
            </div>
            <div class="docs-actions">
              <input
                v-model="docDatasetName"
                type="text"
                placeholder="데이터셋 이름 (선택사항)"
                class="dataset-name-input"
              />
              <button @click="uploadDocuments" class="btn btn-primary" :disabled="uploadingDocs">
                {{ uploadingDocs ? '업로드 중...' : '문서 업로드' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- RAG 구성 모달 -->
      <div v-if="showRAGModal" class="modal-overlay" @click.self="closeRAGModal">
        <div class="modal rag-modal large">
          <div class="modal-header">
            <h3>🧩 RAG 구성</h3>
            <div class="rag-tabs">
              <button :class="['tab', { active: ragTab === 'setup' }]" @click="ragTab = 'setup'">
                ⚙️ 설정
              </button>
              <button :class="['tab', { active: ragTab === 'query' }]" @click="ragTab = 'query'" :disabled="!ragConfig?.vector_store_id">
                💬 RAG 테스트
              </button>
              <button :class="['tab', { active: ragTab === 'history' }]" @click="ragTab = 'history'; loadQueryHistory()" :disabled="!ragConfig">
                📜 히스토리
              </button>
            </div>
            <button @click="closeRAGModal" class="close-btn">&times;</button>
          </div>
          
          <div class="modal-body">
            <!-- 설정 탭 -->
            <div v-if="ragTab === 'setup'">
              <div class="rag-info">
                <p><strong>데이터셋:</strong> {{ ragTarget?.name }}</p>
                <p><strong>문서 수:</strong> {{ ragTarget?.row_count }}개</p>
                <p v-if="ragConfig"><strong>상태:</strong> 
                  <span :class="'status-' + ragConfig.status">{{ getRAGStatusLabel(ragConfig.status) }}</span>
                </p>
              </div>
              
              <!-- AI 키 (가이드) - RAG 구성 생성 후에만 표시 -->
              <div v-if="ragConfig" class="ai-key-section">
                <div class="section-header-right">
                  <button 
                    @click="toggleAIKeyReview" 
                    class="btn btn-review btn-small key-btn"
                    :disabled="aiKeyLoading || !chunkStats?.has_chunks"
                    :class="{ 'is-active': aiKeyLoading || showAIKeyReview }"
                  >
                    <svg
                      :class="{ 'spinning-effect': aiKeyLoading }"
                      class="key-icon"
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="2"
                      stroke-linecap="round"
                      stroke-linejoin="round"
                    >
                      <!-- 배의 키(방향타) - 원형 스티어링 휠 형태 -->
                      <circle cx="12" cy="12" r="9"/>
                      <circle cx="12" cy="12" r="5"/>
                      <line x1="12" y1="3" x2="12" y2="7"/>
                      <line x1="12" y1="17" x2="12" y2="21"/>
                      <line x1="3" y1="12" x2="7" y2="12"/>
                      <line x1="17" y1="12" x2="21" y2="12"/>
                      <line x1="8.5" y1="8.5" x2="10.5" y2="10.5"/>
                      <line x1="13.5" y1="13.5" x2="15.5" y2="15.5"/>
                      <line x1="8.5" y1="15.5" x2="10.5" y2="13.5"/>
                      <line x1="13.5" y1="10.5" x2="15.5" y2="8.5"/>
                    </svg>
                    <span class="key-label">{{ aiKeyLoading ? '분석 중...' : '키' }}</span>
                  </button>
                </div>
                <div v-if="showAIKeyReview && aiKeyReview" class="insight-box">
                  <h4>⚓ 인사이트 결과</h4>
                  <div class="ai-review-result">
                    <div class="review-score">
                      <div class="score-circle" :class="getScoreGrade(aiKeyReview.score)">
                        <span class="score-value">{{ aiKeyReview.score }}</span>
                        <span class="score-label">점</span>
                      </div>
                      <div class="score-info">
                        <span class="grade">{{ aiKeyReview.quality_grade }}</span>
                        <span class="suitability">{{ aiKeyReview.rag_suitability }}</span>
                      </div>
                    </div>
                    <div class="review-details">
                      <p class="summary">{{ aiKeyReview.summary }}</p>
                      
                      <!-- 체크리스트 -->
                      <div v-if="aiKeyReview.checklist" class="checklist-section">
                        <h5>✅ RAG 적합성 체크리스트</h5>
                        <div class="checklist-grid">
                          <div class="checklist-item" :class="{ 'checked': aiKeyReview.checklist.data_quality }">
                            <span class="check-icon">{{ aiKeyReview.checklist.data_quality ? '✅' : '❌' }}</span>
                            <span>데이터 품질</span>
                          </div>
                          <div class="checklist-item" :class="{ 'checked': aiKeyReview.checklist.chunk_size_appropriate }">
                            <span class="check-icon">{{ aiKeyReview.checklist.chunk_size_appropriate ? '✅' : '❌' }}</span>
                            <span>청크 크기 적절성</span>
                          </div>
                          <div class="checklist-item" :class="{ 'checked': aiKeyReview.checklist.search_suitable }">
                            <span class="check-icon">{{ aiKeyReview.checklist.search_suitable ? '✅' : '❌' }}</span>
                            <span>검색 적합성</span>
                          </div>
                          <div class="checklist-item" :class="{ 'checked': !aiKeyReview.checklist.needs_data_augmentation }">
                            <span class="check-icon">{{ !aiKeyReview.checklist.needs_data_augmentation ? '✅' : '⚠️' }}</span>
                            <span>데이터 보강 필요</span>
                          </div>
                          <div class="checklist-item" :class="{ 'checked': aiKeyReview.checklist.ontology_ready }">
                            <span class="check-icon">{{ aiKeyReview.checklist.ontology_ready ? '✅' : '⚠️' }}</span>
                            <span>온톨로지 준비</span>
                          </div>
                        </div>
                      </div>
                      
                      <!-- 데이터 보강 제안 -->
                      <div v-if="aiKeyReview.data_augmentation_suggestions && aiKeyReview.data_augmentation_suggestions.length > 0" class="augmentation-section">
                        <h5>📊 데이터 보강 제안</h5>
                        <ul>
                          <li v-for="(suggestion, idx) in aiKeyReview.data_augmentation_suggestions" :key="idx">{{ suggestion }}</li>
                        </ul>
                      </div>
                      
                      <!-- 예시 필요 -->
                      <div v-if="aiKeyReview.examples_needed && aiKeyReview.examples_needed.length > 0" class="examples-section">
                        <h5>💡 추가 예시 권장</h5>
                        <ul>
                          <li v-for="(example, idx) in aiKeyReview.examples_needed" :key="idx">{{ example }}</li>
                        </ul>
                      </div>
                      
                      <!-- 강점/약점 -->
                      <div v-if="aiKeyReview.strengths && aiKeyReview.strengths.length > 0" class="strengths-section">
                        <h5>💪 강점</h5>
                        <ul>
                          <li v-for="(strength, idx) in aiKeyReview.strengths" :key="idx">{{ strength }}</li>
                        </ul>
                      </div>
                      
                      <div v-if="aiKeyReview.weaknesses && aiKeyReview.weaknesses.length > 0" class="weaknesses-section">
                        <h5>⚠️ 개선 필요</h5>
                        <ul>
                          <li v-for="(weakness, idx) in aiKeyReview.weaknesses" :key="idx">{{ weakness }}</li>
                        </ul>
                      </div>
                      
                      <!-- 권장사항 -->
                      <div v-if="aiKeyReview.recommendations" class="recommendations">
                        <h5>📋 권장사항</h5>
                        <ul>
                          <li v-for="(rec, idx) in aiKeyReview.recommendations" :key="idx">{{ rec }}</li>
                        </ul>
                      </div>
                      
                      <!-- 온톨로지 추천 -->
                      <div v-if="aiKeyReview.ontology_recommendation" class="ontology-recommendation">
                        <h5>🌐 온톨로지 활용</h5>
                        <p>{{ aiKeyReview.ontology_recommendation }}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              
              <!-- 청크 통계 -->
              <div v-if="chunkStats" class="chunk-stats">
                <h4>📊 청크 현황</h4>
                <div class="stats-grid">
                  <div class="stat-item">
                    <span class="stat-value">{{ chunkStats.total_chunks }}</span>
                    <span class="stat-label">총 청크</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ chunkStats.avg_chunk_size }}</span>
                    <span class="stat-label">평균 크기</span>
                  </div>
                  <div class="stat-item">
                    <span class="stat-value">{{ chunkStats.classification_rate }}%</span>
                    <span class="stat-label">분류 완료</span>
                  </div>
                </div>
              </div>
              
              <!-- 청크 설정 -->
              <div class="chunk-config">
                <h4>⚙️ 청크 설정</h4>
                <div class="form-row">
                  <div class="form-group half">
                    <label>청크 크기 (문자)</label>
                    <input v-model.number="chunkSize" type="number" min="100" max="2000" class="form-input" />
                  </div>
                  <div class="form-group half">
                    <label>오버랩 크기 (문자)</label>
                    <input v-model.number="chunkOverlap" type="number" min="0" max="500" class="form-input" />
                  </div>
                </div>
                <button @click="runChunking" class="btn btn-primary btn-full" :disabled="chunking">
                  {{ chunking ? '청크 분할 중...' : '🔪 청크 분할 실행' }}
                </button>
              </div>
              
              <!-- 온톨로지 선택 (RAG 구성 생성 전) -->
              <div v-if="!ragConfig" class="ontology-select-section">
                <h4>🌐 온톨로지 선택 (선택사항)</h4>
                <div class="form-group">
                  <label>온톨로지 선택</label>
                  <select v-model="ragOntologyId" class="form-select">
                    <option value="">온톨로지를 선택하세요 (선택사항)</option>
                    <option v-for="ont in ontologies" :key="ont.id" :value="ont.id">
                      {{ ont.name }}
                    </option>
                  </select>
                  <p class="form-hint">온톨로지를 선택하면 온톨로지 RAG 기능을 사용할 수 있습니다.</p>
                </div>
              </div>
              
              <!-- RAG 콘텐츠 강화 (LLM) -->
              <div v-if="ragConfig && chunkStats && chunkStats.has_chunks" class="chunk-enhancement-section">
                <h4>✨ RAG 콘텐츠 강화 (LLM)</h4>
                <p class="section-desc">LLM을 사용하여 청크 내용을 보강하고 개선합니다.</p>
                
                <div class="enhancement-options">
                  <div class="form-group">
                    <label>강화 모드 선택</label>
                    <select v-model="enhancementMode" class="form-select">
                      <option value="summarize">📝 요약 보강 (청크 내용을 요약하여 명확성 향상)</option>
                      <option value="expand">📚 확장 보강 (관련 정보 추가하여 컨텍스트 확장)</option>
                      <option value="examples">💡 예시 추가 (청크와 관련된 예시 생성)</option>
                      <option value="qa">❓ Q&A 생성 (청크 기반 질문-답변 쌍 생성)</option>
                      <option value="keywords">🔑 키워드 추출 (중요 키워드 및 태그 추출)</option>
                    </select>
                  </div>
                  
                  <div class="form-group">
                    <label>처리할 청크 범위</label>
                    <select v-model="enhancementScope" class="form-select">
                      <option value="all">전체 청크</option>
                      <option value="unclassified">분류되지 않은 청크만</option>
                      <option value="classified">분류된 청크만</option>
                      <option value="category">특정 카테고리만</option>
                    </select>
                  </div>
                  
                  <div v-if="enhancementScope === 'category'" class="form-group">
                    <label>카테고리 선택</label>
                    <select v-model="enhancementCategoryId" class="form-select">
                      <option value="">카테고리를 선택하세요</option>
                      <option v-for="cat in enhancementCategories" :key="cat.id" :value="cat.id">
                        {{ cat.name }}
                      </option>
                    </select>
                  </div>
                  
                  <div class="form-group">
                    <label>배치 크기 (한 번에 처리할 청크 수)</label>
                    <input v-model.number="enhancementBatchSize" type="number" min="1" max="50" value="10" class="form-input" />
                  </div>
                </div>
                
                <button 
                  @click="runChunkEnhancement" 
                  class="btn btn-enhance btn-full" 
                  :disabled="enhancingChunks || (enhancementScope === 'category' && !enhancementCategoryId)"
                >
                  <span :class="{ 'spinning': enhancingChunks }">✨</span>
                  {{ enhancingChunks ? '강화 중...' : '✨ RAG 콘텐츠 강화 실행' }}
                </button>
                
                <div v-if="enhancementProgress" class="enhancement-progress">
                  <div class="progress-bar">
                    <div class="progress-fill" :style="{ width: enhancementProgress + '%' }"></div>
                  </div>
                  <p class="progress-text">{{ enhancementProgressText }}</p>
                </div>
                
                <div v-if="enhancementResult" class="enhancement-result">
                  <h5>✅ 강화 완료</h5>
                  <div class="result-stats">
                    <span>처리된 청크: {{ enhancementResult.processed }}개</span>
                    <span>성공: {{ enhancementResult.success }}개</span>
                    <span>실패: {{ enhancementResult.failed }}개</span>
                  </div>
                </div>
              </div>
              
              <!-- 청크 분류 (RAG 구성 생성 후) -->
              <div v-if="ragConfig && chunkStats && chunkStats.has_chunks" class="chunk-classify">
                <h4>🏷️ 청크 분류 (온톨로지)</h4>
                <div class="form-group">
                  <label>온톨로지 선택</label>
                  <select v-model="ragOntologyId" @change="updateRAGConfigOntology" class="form-select">
                    <option value="">온톨로지를 선택하세요</option>
                    <option v-for="ont in ontologies" :key="ont.id" :value="ont.id">
                      {{ ont.name }}
                    </option>
                  </select>
                  <p class="form-hint">온톨로지를 선택하면 온톨로지 RAG 기능을 사용할 수 있습니다.</p>
                </div>
                <button 
                  @click="runChunkClassification" 
                  class="btn btn-classify btn-full" 
                  :disabled="!ragOntologyId || classifyingChunks"
                >
                  {{ classifyingChunks ? '분류 중...' : '🏷️ 청크 분류 실행' }}
                </button>
              </div>
              
              <!-- 벡터 DB 생성 - RAG 구성 생성 후에만 표시 -->
              <div v-if="ragConfig && chunkStats && chunkStats.has_chunks" class="vector-db-section">
                <h4>🗄️ 벡터 DB (ChromaDB)</h4>
                <div v-if="ragConfig?.vector_store_id" class="vector-status ready">
                  <span class="status-icon">✅</span>
                  <span>벡터 DB 준비 완료: {{ ragConfig.vector_store_id }}</span>
                </div>
                <button 
                  @click="createVectorStore" 
                  class="btn btn-vector btn-full" 
                  :disabled="vectorizing"
                >
                  {{ vectorizing ? '벡터화 중...' : (ragConfig?.vector_store_id ? '🔄 벡터 DB 재생성' : '🗄️ 벡터 DB 생성') }}
                </button>
              </div>
              
              <!-- 청크 미리보기 -->
              <div v-if="chunkStats && chunkStats.has_chunks" class="chunk-preview">
                <div class="preview-header">
                  <h4>📋 청크 미리보기</h4>
                  <button @click="loadChunks" class="btn btn-small btn-secondary">새로고침</button>
                </div>
                <div v-if="chunks.length > 0" class="chunk-list">
                  <div v-for="chunk in chunks" :key="chunk.id" class="chunk-item">
                    <div class="chunk-header">
                      <span class="chunk-index">#{{ chunk.chunk_index + 1 }}</span>
                      <span class="chunk-source">{{ chunk.metadata?.source_filename }}</span>
                      <span v-if="chunk.category_name" class="chunk-category">
                        {{ chunk.category_name }}
                      </span>
                      <span v-if="chunk.enhanced_content" class="chunk-enhanced-badge">
                        ✨ 강화됨
                      </span>
                    </div>
                    <div v-if="chunk.enhanced_content" class="chunk-enhanced-content">
                      <div class="enhanced-label">✨ LLM 강화 내용:</div>
                      <div class="chunk-content">{{ chunk.enhanced_content }}</div>
                    </div>
                    <div class="chunk-content" :class="{ 'has-enhanced': chunk.enhanced_content }">
                      {{ chunk.content }}
                    </div>
                  </div>
                </div>
                <p v-else class="no-data">청크가 없습니다.</p>
              </div>
            </div>
            
            <!-- RAG 테스트 탭 -->
            <div v-if="ragTab === 'query'" class="rag-query-section">
              <div class="query-mode-selector">
                <div class="mode-header-row">
                  <div class="mode-selector-left">
                    <label>RAG 모드:</label>
                    <div class="mode-buttons">
                      <button :class="['mode-btn', { active: ragQueryMode === 'basic' }]" @click="switchRAGMode('basic')">
                        📄 기본 RAG
                      </button>
                      <button 
                        :class="['mode-btn', { active: ragQueryMode === 'ontology' }]" 
                        @click="switchRAGMode('ontology')" 
                        :disabled="!ragConfig?.ontology_id || !ragConfig?.vector_store_id"
                        :title="!ragConfig?.ontology_id ? '온톨로지를 선택해주세요' : (!ragConfig?.vector_store_id ? '벡터 DB를 먼저 생성해주세요' : '')"
                      >
                        🌐 온톨로지 RAG
                      </button>
                    </div>
                  </div>
                  <button 
                    v-if="ragConfig?.id" 
                    @click="showAPIUsageGuide = !showAPIUsageGuide" 
                    class="btn btn-secondary btn-api-export"
                  >
                    📤 API 내보내기
                  </button>
                </div>
                <p class="mode-desc">
                  {{ ragQueryMode === 'basic' ? '청크 유사도 기반 검색' : '카테고리 관계를 활용한 확장 검색' }}
                </p>
                <div v-if="!ragConfig?.ontology_id" class="mode-warning">
                  ⚠️ 온톨로지 RAG를 사용하려면 먼저 온톨로지를 선택하고 청크를 분류해야 합니다.
                </div>
                <div v-if="ragConfig?.ontology_id && !ragConfig?.vector_store_id" class="mode-warning">
                  ⚠️ 벡터 DB를 먼저 생성해주세요.
                </div>
              </div>
              
              <!-- API 사용법 안내 슬라이드 패널 -->
              <div v-if="showAPIUsageGuide" class="api-usage-overlay" @click="showAPIUsageGuide = false">
                <div class="api-usage-slide-panel" @click.stop>
                <div class="slide-panel-header">
                  <h4>📚 RAG API 사용법</h4>
                  <button @click="showAPIUsageGuide = false" class="btn-close-small">×</button>
                </div>
                <div class="slide-panel-content">
                  <div class="api-endpoint-section">
                    <h5>🔗 엔드포인트</h5>
                    <div class="code-block">
                      <code>POST {{ getAPIBaseURL() }}/api/rag/query</code>
                    </div>
                  </div>
                  
                  <div class="api-request-section">
                    <h5>📝 요청 예시</h5>
                    <div class="code-block">
                      <pre>{{ getRequestExample() }}</pre>
                    </div>
                  </div>
                  
                  <div class="api-response-section">
                    <h5>📥 응답 예시</h5>
                    <div class="code-block">
                      <pre>{{ getResponseExample() }}</pre>
                    </div>
                  </div>
                  
                  <div class="api-params-section">
                    <h5>⚙️ 파라미터 설명</h5>
                    <table class="params-table">
                      <thead>
                        <tr>
                          <th>파라미터</th>
                          <th>타입</th>
                          <th>설명</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td><code>rag_config_id</code></td>
                          <td>integer</td>
                          <td>RAG 구성 ID (필수)</td>
                        </tr>
                        <tr>
                          <td><code>query</code></td>
                          <td>string</td>
                          <td>검색할 질문 (필수)</td>
                        </tr>
                        <tr>
                          <td><code>mode</code></td>
                          <td>string</td>
                          <td>RAG 모드: "basic" 또는 "ontology" (기본값: "basic")</td>
                        </tr>
                        <tr>
                          <td><code>top_k</code></td>
                          <td>integer</td>
                          <td>반환할 최대 청크 수 (기본값: 5)</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                  
                  <div class="api-curl-section">
                    <h5>💻 cURL 예시</h5>
                    <div class="code-block">
                      <pre>{{ getCurlExample() }}</pre>
                    </div>
                  </div>
                </div>
              </div>
              </div>
              
              <div class="query-input-section">
                <textarea 
                  v-model="ragQuery" 
                  placeholder="질문을 입력하세요..." 
                  class="query-input"
                  rows="3"
                ></textarea>
                <button @click="executeRAGQuery" class="btn btn-primary" :disabled="!ragQuery || ragQuerying">
                  {{ ragQuerying ? '검색 중...' : '🔍 RAG 검색' }}
                </button>
              </div>
              
              <div v-if="ragResponse" class="rag-response">
                <div class="response-header">
                  <h4>💬 응답</h4>
                  <span class="latency">{{ ragResponse.latency_ms }}ms</span>
                </div>
                <div class="response-answer">{{ ragResponse.answer }}</div>
                
                <!-- 그래프 시각화 (온톨로지 모드일 때) -->
                <div v-if="ragQueryMode === 'ontology' && ragResponse.retrieved_chunks && ragResponse.retrieved_chunks.length > 0" 
                     class="rag-graph-view">
                  <h5>🌐 검색 경로 그래프</h5>
                  <div class="graph-view-toggle">
                    <button 
                      :class="['toggle-btn', { active: ragGraphViewMode === 'graph' }]"
                      @click="ragGraphViewMode = 'graph'"
                    >
                      📊 그래프
                    </button>
                    <button 
                      :class="['toggle-btn', { active: ragGraphViewMode === 'list' }]"
                      @click="ragGraphViewMode = 'list'"
                    >
                      📋 리스트
                    </button>
                  </div>
                  
                  <!-- 그래프 뷰 -->
                  <div v-if="ragGraphViewMode === 'graph'" class="rag-graph-container" ref="ragGraphContainer">
                    <svg :width="ragGraphWidth" :height="ragGraphHeight" class="rag-graph-svg"
                         :style="{ transform: `translate(${ragPanX}px, ${ragPanY}px) scale(${ragZoom})`, transformOrigin: 'center center' }">
                      <defs>
                        <marker id="rag-arrow-causes" viewBox="0 0 10 10" refX="28" refY="5"
                          markerWidth="4" markerHeight="4" orient="auto-start-reverse">
                          <path d="M 0 0 L 10 5 L 0 10 z" fill="#e74c3c" />
                        </marker>
                        <marker id="rag-arrow-relates_to" viewBox="0 0 10 10" refX="28" refY="5"
                          markerWidth="4" markerHeight="4" orient="auto-start-reverse">
                          <path d="M 0 0 L 10 5 L 0 10 z" fill="#95a5a6" />
                        </marker>
                        <marker id="rag-arrow-direct" viewBox="0 0 10 10" refX="28" refY="5"
                          markerWidth="4" markerHeight="4" orient="auto-start-reverse">
                          <path d="M 0 0 L 10 5 L 0 10 z" fill="#3498db" />
                        </marker>
                        <radialGradient id="ragCenterGlow" cx="50%" cy="50%" r="50%">
                          <stop offset="0%" stop-color="#667eea" stop-opacity="0.2"/>
                          <stop offset="100%" stop-color="#667eea" stop-opacity="0"/>
                        </radialGradient>
                      </defs>
                      
                      <!-- 중앙 쿼리 노드 (Compass 스타일) -->
                      <g class="center-query" :transform="'translate(' + ragGraphWidth/2 + ',' + ragGraphHeight/2 + ')'">
                        <circle r="100" fill="url(#ragCenterGlow)" class="center-glow"/>
                        <circle r="70" fill="white" stroke="#667eea" stroke-width="2" fill-opacity="0.9" class="center-circle"/>
                        <text dy="-0.3em" text-anchor="middle" class="center-title" fill="#667eea" font-size="14px" font-weight="bold">
                          {{ ragQuery || '쿼리' }}
                        </text>
                        <text dy="1.2em" text-anchor="middle" class="center-count" fill="#666" font-size="11px">
                          {{ ragGraphNodes.length }}개 카테고리
                        </text>
                      </g>
                      
                      <!-- 링크 (관계) - Compass 스타일 -->
                      <g class="rag-links">
                        <g v-for="(link, idx) in ragGraphLinks" :key="idx" class="link-group"
                           :class="{ 'selected': ragSelectedLink && ragSelectedLink.source === link.source && ragSelectedLink.target === link.target }"
                           @click.stop="ragSelectedLink = link">
                          <!-- 투명한 넓은 선 (클릭 영역) -->
                          <line
                            :x1="getRAGNodePosition(link.source).x"
                            :y1="getRAGNodePosition(link.source).y"
                            :x2="getRAGNodePosition(link.target).x"
                            :y2="getRAGNodePosition(link.target).y"
                            stroke="rgba(100,126,234,0.01)"
                            stroke-width="25"
                            class="link-hitarea"
                            style="pointer-events: stroke; cursor: pointer;"
                          />
                          <!-- 실제 보이는 선 -->
                          <line
                            :x1="getRAGNodePosition(link.source).x"
                            :y1="getRAGNodePosition(link.source).y"
                            :x2="getRAGNodePosition(link.target).x"
                            :y2="getRAGNodePosition(link.target).y"
                            :stroke="getRAGLinkColor(link)"
                            :stroke-width="ragSelectedLink && ragSelectedLink.source === link.source && ragSelectedLink.target === link.target ? 3 : 1.5"
                            :stroke-opacity="ragSelectedLink && ragSelectedLink.source === link.source && ragSelectedLink.target === link.target ? 0.8 : 0.4"
                            :marker-end="'url(#rag-arrow-' + (link.type || 'direct') + ')'"
                            class="rag-link-line"
                          />
                          <!-- 관계 라벨 (선택 시 표시) -->
                          <text v-if="ragSelectedLink && ragSelectedLink.source === link.source && ragSelectedLink.target === link.target"
                            :x="(getRAGNodePosition(link.source).x + getRAGNodePosition(link.target).x) / 2"
                            :y="(getRAGNodePosition(link.source).y + getRAGNodePosition(link.target).y) / 2 - 10"
                            text-anchor="middle"
                            class="link-label-visible"
                            :fill="getRAGLinkColor(link)"
                          >
                            {{ getRAGLinkLabel(link.type || 'direct') }}
                          </text>
                        </g>
                      </g>
                      
                      <!-- 노드 (카테고리) - Compass 스타일 -->
                      <g class="rag-nodes">
                        <g v-for="node in ragGraphNodes" 
                           :key="node.id" 
                           class="rag-node-group"
                           :class="{ 
                             'selected': ragSelectedNode && ragSelectedNode.id === node.id,
                             'highlighted': ragHoveredNode === node.id,
                             'dragging': ragDraggingNode === node.id
                           }"
                           @mousedown.stop="startRAGNodeDrag($event, node)"
                           @dblclick.stop="selectRAGNode(node)"
                           @mouseenter.stop="ragHoveredNode = node.id"
                           @mouseleave.stop="ragHoveredNode = null">
                          <!-- 메인 노드 -->
                          <circle
                            :cx="getRAGNodePosition(node.id).x"
                            :cy="getRAGNodePosition(node.id).y"
                            :r="getRAGNodeRadius(node)"
                            :fill="getRAGNodeColor(node)"
                            :stroke="getRAGNodeStroke(node)"
                            :stroke-width="getRAGNodeStrokeWidth(node)"
                            class="rag-node-circle"
                          />
                          <!-- 노드 라벨 -->
                          <text 
                            :x="getRAGNodePosition(node.id).x"
                            :y="getRAGNodePosition(node.id).y"
                            dy=".35em" 
                            text-anchor="middle" 
                            class="rag-node-label"
                            :font-size="ragHoveredNode === node.id ? '13px' : '11px'"
                          >
                            {{ truncateRAGLabel(node.name, ragHoveredNode === node.id ? 20 : 10) }}
                          </text>
                          <!-- 단계 표시 -->
                          <g v-if="node.depth > 1">
                            <circle
                              :cx="getRAGNodePosition(node.id).x + getRAGNodeRadius(node) - 5"
                              :cy="getRAGNodePosition(node.id).y - getRAGNodeRadius(node) + 5"
                              r="8"
                              :fill="getRAGDepthColor(node.depth)"
                              stroke="white"
                              stroke-width="1"
                              class="depth-badge"
                            />
                            <text
                              :x="getRAGNodePosition(node.id).x + getRAGNodeRadius(node) - 5"
                              :y="getRAGNodePosition(node.id).y - getRAGNodeRadius(node) + 5"
                              dy=".35em"
                              text-anchor="middle"
                              fill="white"
                              font-size="8px"
                              font-weight="bold"
                              class="depth-text"
                            >
                              {{ node.depth }}
                            </text>
                          </g>
                        </g>
                      </g>
                    </svg>
                    
                    <!-- 노드 상세 정보 패널 -->
                    <div v-if="ragSelectedNode && ragSelectedNodeChunks.length > 0" class="rag-node-detail-panel">
                      <div class="detail-header">
                        <h4>{{ ragSelectedNode.name }}</h4>
                        <button @click="ragSelectedNode = null; ragSelectedNodeChunks = []" class="close-btn">×</button>
                      </div>
                      <div class="detail-content">
                        <div class="chunk-summary">
                          <p class="chunk-count">📚 참조 문서: <strong>{{ ragSelectedNodeChunks.length }}개</strong></p>
                          <p v-if="ragSelectedNode" class="category-info">카테고리: <strong>{{ ragSelectedNode.name }}</strong></p>
                        </div>
                        <div class="chunk-list">
                          <div v-for="(chunk, idx) in ragSelectedNodeChunks" :key="idx" class="chunk-item">
                            <div class="chunk-header">
                              <span class="similarity">{{ (chunk.similarity * 100).toFixed(1) }}%</span>
                              <span v-if="chunk.source" class="source">📄 {{ chunk.source }}</span>
                              <span v-if="chunk.depth && chunk.depth > 1" class="depth-badge-panel">단계 {{ chunk.depth }}</span>
                            </div>
                            <div class="chunk-content">{{ chunk.content || chunk.text || '' }}</div>
                          </div>
                          <div v-if="ragSelectedNodeChunks.length === 0" class="no-chunks">
                            이 카테고리에 대한 참조 문서가 없습니다.
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <!-- 리스트 뷰 -->
                  <div v-if="ragGraphViewMode === 'list'" class="retrieved-chunks">
                    <h5>📚 검색된 청크 ({{ ragResponse.retrieved_chunks.length }}개)</h5>
                    <div class="retrieved-list">
                      <div v-for="(chunk, idx) in ragResponse.retrieved_chunks" :key="idx" class="retrieved-item">
                        <div class="retrieved-header">
                          <span class="similarity">{{ (chunk.similarity * 100).toFixed(1) }}%</span>
                          <span v-if="chunk.category_name" class="category">{{ chunk.category_name }}</span>
                          <span v-if="chunk.from_related" class="from-related">관련 카테고리</span>
                          <span v-if="chunk.depth" class="depth-badge-list">단계 {{ chunk.depth }}</span>
                        </div>
                        <div class="retrieved-content">{{ chunk.content.substring(0, 300) }}...</div>
                      </div>
                    </div>
                  </div>
                </div>
                
                <!-- 기본 모드일 때는 리스트만 표시 -->
                <div v-else class="retrieved-chunks">
                  <h5>📚 검색된 청크 ({{ ragResponse.retrieved_chunks.length }}개)</h5>
                  <div class="retrieved-list">
                    <div v-for="(chunk, idx) in ragResponse.retrieved_chunks" :key="idx" class="retrieved-item">
                      <div class="retrieved-header">
                        <span class="similarity">{{ (chunk.similarity * 100).toFixed(1) }}%</span>
                        <span v-if="chunk.category_name" class="category">{{ chunk.category_name }}</span>
                        <span v-if="chunk.from_related" class="from-related">관련 카테고리</span>
                      </div>
                      <div class="retrieved-content">{{ chunk.content.substring(0, 300) }}...</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            
            <!-- 히스토리 탭 -->
            <div v-if="ragTab === 'history'" class="rag-history-section">
              <div v-if="queryHistory.length > 0" class="history-list">
                <div v-for="log in queryHistory" :key="log.id" class="history-item">
                  <div class="history-header">
                    <span class="mode-badge" :class="log.mode">{{ log.mode === 'basic' ? '기본' : '온톨로지' }}</span>
                    <span class="timestamp">{{ formatDate(log.created_at) }}</span>
                    <span class="latency">{{ log.latency_ms }}ms</span>
                  </div>
                  <div class="history-query">Q: {{ log.query }}</div>
                  <div class="history-response">A: {{ log.response }}</div>
                </div>
              </div>
              <p v-else class="no-data">쿼리 히스토리가 없습니다.</p>
            </div>
          </div>
          
          <div class="modal-footer">
            <button v-if="ragConfig" @click="closeRAGModal" class="btn btn-secondary">닫기</button>
            <button v-else @click="saveRAGConfig" class="btn btn-primary" :disabled="!chunkStats?.has_chunks">
              🚀 RAG 구성 생성
            </button>
          </div>
        </div>
      </div>
      
      <!-- 분류 모달 -->
      <div v-if="showClassifyModal" class="modal-overlay" @click.self="closeClassifyModal">
        <div class="modal classify-modal">
          <div class="modal-header">
            <h3>🏷️ 온톨로지로 분류하기</h3>
            <button @click="closeClassifyModal" class="close-btn">&times;</button>
          </div>
          <div class="modal-body">
            <div class="classify-info">
              <p><strong>데이터셋:</strong> {{ classifyTarget?.name }}</p>
              <p><strong>총 행 수:</strong> {{ classifyTarget?.row_count?.toLocaleString() }}개</p>
            </div>
            
            <div class="form-group">
              <label>온톨로지 선택 *</label>
              <select v-model="classifyOntologyId" @change="loadOntologyCategories" class="form-select">
                <option value="">온톨로지를 선택하세요</option>
                <option v-for="ont in ontologies" :key="ont.id" :value="ont.id">
                  {{ ont.name }} {{ ont.description ? `- ${ont.description}` : '' }}
                </option>
              </select>
            </div>
            
            <div v-if="classifyCategories.length > 0" class="category-preview">
              <label>카테고리 ({{ classifyCategories.length }}개)</label>
              <div class="category-tags">
                <span v-for="cat in classifyCategories" :key="cat.id" class="category-tag">
                  {{ cat.name }}
                </span>
              </div>
            </div>
            
            <div class="form-group">
              <label>분류할 텍스트 컬럼 *</label>
              <select v-model="classifySourceColumn" @change="loadClassifyPreview" class="form-select">
                <option value="">컬럼을 선택하세요</option>
                <option v-for="col in classifyTarget?.columns || []" :key="col" :value="col">
                  {{ col }}
                </option>
              </select>
            </div>
            
            <div v-if="classifyPreview.length > 0" class="preview-section">
              <label>미리보기 (처음 5개)</label>
              <div class="preview-list">
                <div v-for="item in classifyPreview" :key="item.id" class="preview-item">
                  <span class="preview-index">#{{ item.row_index + 1 }}</span>
                  <span class="preview-text">{{ item.text || '(빈 값)' }}</span>
                </div>
              </div>
            </div>
            
            <div class="form-row">
              <div class="form-group half">
                <label>결과 컬럼명</label>
                <input v-model="classifyResultColumn" type="text" placeholder="분류_결과" class="form-input" />
              </div>
              <div class="form-group half">
                <label>신뢰도 컬럼명</label>
                <input v-model="classifyConfidenceColumn" type="text" placeholder="분류_신뢰도" class="form-input" />
              </div>
            </div>
            
            <div v-if="classifyProgress" class="progress-section">
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: classifyProgress + '%' }"></div>
              </div>
              <p class="progress-text">{{ classifyProgressText }}</p>
            </div>
          </div>
          <div class="modal-footer">
            <button @click="closeClassifyModal" class="btn btn-secondary">취소</button>
            <button 
              @click="runClassification" 
              class="btn btn-primary"
              :disabled="!canRunClassification || classifying"
            >
              {{ classifying ? '분류 중...' : '분류 시작' }}
            </button>
          </div>
        </div>
      </div>

      <!-- 데이터셋 목록 -->
      <div class="card datasets-card">
        <h3>데이터셋 목록 ({{ datasets.length }})</h3>
        <div v-if="loading" class="loading">로딩 중...</div>
        <div v-else-if="datasets.length === 0" class="empty-state">
          <p>업로드된 데이터셋이 없습니다.</p>
        </div>
        <div v-else class="datasets-list">
          <div
            v-for="dataset in datasets"
            :key="dataset.id"
            class="dataset-item"
            @click="selectDataset(dataset)"
          >
            <div class="dataset-info">
              <h4>{{ dataset.name }}</h4>
              <div class="dataset-meta">
                <span>파일: {{ dataset.filename }}</span>
                <span>행: {{ dataset.row_count.toLocaleString() }}개</span>
                <span>컬럼: {{ dataset.column_count }}개</span>
                <span>타입: {{ dataset.file_type.toUpperCase() }}</span>
              </div>
            </div>
            <div class="dataset-actions">
              <button v-if="dataset.file_type === 'document'" 
                      @click.stop="openRAGModal(dataset)" 
                      class="btn btn-small btn-rag">
                🧩 RAG 구성
              </button>
              <button @click.stop="openClassifyModal(dataset)" class="btn btn-small btn-classify">
                🏷️ 분류
              </button>
              <button @click.stop="deleteDataset(dataset.id)" class="btn btn-small btn-danger">
                삭제
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- 데이터 테이블 뷰 (빅쿼리 스타일) -->
      <div v-if="selectedDataset" class="card data-table-card">
        <div class="table-header">
          <h3>{{ selectedDataset.name }}</h3>
          <div class="table-controls">
            <span class="row-count">{{ totalRows.toLocaleString() }}개 행</span>
            <button @click="closeDataset" class="btn btn-small btn-secondary">닫기</button>
          </div>
        </div>
        
        <div v-if="loadingRows" class="loading">데이터 로딩 중...</div>
        <div v-else class="table-container">
          <div class="table-wrapper">
            <table class="data-table">
              <thead>
                <tr>
                  <th class="row-number">#</th>
                  <th v-for="column in columns" :key="column" class="table-header-cell">
                    {{ column }}
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, idx) in rows" :key="row.id" class="table-row">
                  <td class="row-number">{{ (currentPage - 1) * pageSize + idx + 1 }}</td>
                  <td v-for="column in columns" :key="column" class="table-cell">
                    {{ formatCellValue(row.data[column]) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          
          <!-- 페이지네이션 -->
          <div class="pagination">
            <button
              @click="changePage(currentPage - 1)"
              :disabled="currentPage === 1"
              class="btn btn-small"
            >
              이전
            </button>
            <span class="page-info">
              페이지 {{ currentPage }} / {{ totalPages }} 
              ({{ ((currentPage - 1) * pageSize + 1).toLocaleString() }} - 
              {{ Math.min(currentPage * pageSize, totalRows).toLocaleString() }} / 
              {{ totalRows.toLocaleString() }})
            </span>
            <button
              @click="changePage(currentPage + 1)"
              :disabled="currentPage >= totalPages"
              class="btn btn-small"
            >
              다음
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { dataAPI, ontologyAPI, categoryAPI, ragAPI } from '../services/api'
import * as d3Force from 'd3-force'

export default {
  name: 'DataManagement',
  data() {
    return {
      datasets: [],
      loading: false,
      uploading: false,
      selectedFile: null,
      datasetName: '',
      selectedDataset: null,
      columns: [],
      rows: [],
      loadingRows: false,
      currentPage: 1,
      pageSize: 100,
      totalRows: 0,
      // 업로드 모드
      uploadMode: 'data',  // 'data' or 'document'
      // 문서 업로드 관련
      selectedDocs: [],
      docDatasetName: '',
      uploadingDocs: false,
      // RAG 관련
      showRAGModal: false,
      ragTarget: null,
      ragTab: 'setup',
      ragConfig: null,
      chunkStats: null,
      chunkSize: 500,
      chunkOverlap: 50,
      chunking: false,
      ragOntologyId: '',
      classifyingChunks: false,
      chunks: [],
      vectorizing: false,
      // AI Key
      aiKeyLoading: false,
      aiKeyReview: null,
      showAIKeyReview: false,
      // RAG Query
      ragQueryMode: 'basic',
      ragQuery: '',
      ragQuerying: false,
      ragResponse: null,
      queryHistory: [],
      showAPIUsageGuide: false,
      // RAG 그래프 시각화
      ragGraphViewMode: 'graph', // graph, list
      ragGraphNodes: [],
      ragGraphLinks: [],
      ragNodePositions: {},
      ragHoveredNode: null,
      ragHoveredLink: null,
      ragSelectedNode: null,
      ragSelectedNodeChunks: [],
      ragGraphWidth: 800,
      ragGraphHeight: 500,
      ragSimulation: null,
      ragPanX: 0,
      ragPanY: 0,
      ragZoom: 1,
      ragDraggingNode: null,
      ragDragStart: null,
      ragSelectedLink: null,
      // RAG 콘텐츠 강화
      enhancementMode: 'summarize',
      enhancementScope: 'all',
      enhancementCategoryId: '',
      enhancementCategories: [],
      enhancementBatchSize: 10,
      enhancingChunks: false,
      enhancementProgress: 0,
      enhancementProgressText: '',
      enhancementResult: null,
      // 분류 관련
      showClassifyModal: false,
      classifyTarget: null,
      ontologies: [],
      classifyOntologyId: '',
      classifyCategories: [],
      classifySourceColumn: '',
      classifyResultColumn: '분류_결과',
      classifyConfidenceColumn: '분류_신뢰도',
      classifyPreview: [],
      classifying: false,
      classifyProgress: 0,
      classifyProgressText: ''
    }
  },
  computed: {
    totalPages() {
      return Math.ceil(this.totalRows / this.pageSize)
    },
    canRunClassification() {
      return this.classifyOntologyId && this.classifySourceColumn && this.classifyCategories.length > 0
    }
  },
  mounted() {
    this.loadDatasets()
    this.loadOntologies()
  },
  methods: {
    async loadDatasets() {
      this.loading = true
      try {
        const response = await dataAPI.getAll()
        this.datasets = response.data.datasets
      } catch (error) {
        console.error('데이터셋 로딩 실패:', error)
        alert('데이터셋을 불러오는데 실패했습니다.')
      } finally {
        this.loading = false
      }
    },
    triggerFileInput() {
      this.$refs.fileInput.click()
    },
    handleFileSelect(event) {
      const file = event.target.files[0]
      if (file) {
        this.selectedFile = file
        this.datasetName = file.name.split('.')[0]
      }
    },
    handleDrop(event) {
      event.preventDefault()
      const file = event.dataTransfer.files[0]
      if (file && (file.name.endsWith('.csv') || file.name.endsWith('.xlsx') || file.name.endsWith('.xls'))) {
        this.selectedFile = file
        this.datasetName = file.name.split('.')[0]
      } else {
        alert('CSV 또는 Excel 파일만 업로드 가능합니다.')
      }
    },
    async uploadFile() {
      if (!this.selectedFile) return
      
      this.uploading = true
      try {
        const formData = new FormData()
        formData.append('file', this.selectedFile)
        if (this.datasetName) {
          formData.append('name', this.datasetName)
        }
        
        await dataAPI.upload(formData, this.datasetName)
        this.selectedFile = null
        this.datasetName = ''
        this.$refs.fileInput.value = ''
        await this.loadDatasets()
        alert('파일이 성공적으로 업로드되었습니다.')
      } catch (error) {
        console.error('파일 업로드 실패:', error)
        alert('파일 업로드에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.uploading = false
      }
    },
    async selectDataset(dataset) {
      this.selectedDataset = dataset
      this.currentPage = 1
      await this.loadDataRows()
    },
    async loadDataRows() {
      if (!this.selectedDataset) return
      
      this.loadingRows = true
      try {
        const response = await dataAPI.getRows(
          this.selectedDataset.id,
          this.currentPage,
          this.pageSize
        )
        this.columns = response.data.columns
        this.rows = response.data.rows
        this.totalRows = response.data.total_count
      } catch (error) {
        console.error('데이터 로딩 실패:', error)
        alert('데이터를 불러오는데 실패했습니다.')
      } finally {
        this.loadingRows = false
      }
    },
    async changePage(page) {
      if (page < 1 || page > this.totalPages) return
      this.currentPage = page
      await this.loadDataRows()
      // 테이블 상단으로 스크롤
      const tableCard = document.querySelector('.data-table-card')
      if (tableCard) {
        tableCard.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    },
    async deleteDataset(datasetId) {
      if (!confirm('정말 이 데이터셋을 삭제하시겠습니까?')) {
        return
      }
      try {
        await dataAPI.delete(datasetId)
        if (this.selectedDataset && this.selectedDataset.id === datasetId) {
          this.selectedDataset = null
          this.rows = []
          this.columns = []
        }
        await this.loadDatasets()
        alert('데이터셋이 삭제되었습니다.')
      } catch (error) {
        console.error('데이터셋 삭제 실패:', error)
        alert('데이터셋 삭제에 실패했습니다.')
      }
    },
    closeDataset() {
      this.selectedDataset = null
      this.rows = []
      this.columns = []
      this.currentPage = 1
    },
    formatCellValue(value) {
      if (value === null || value === undefined || value === '') {
        return ''
      }
      // 숫자로 변환 가능하면 포맷팅
      if (typeof value === 'number' || (!isNaN(value) && value !== '')) {
        return Number(value).toLocaleString()
      }
      return String(value)
    },
    // 분류 관련 메소드
    async loadOntologies() {
      try {
        const response = await ontologyAPI.getAll()
        this.ontologies = response.data
      } catch (error) {
        console.error('온톨로지 로딩 실패:', error)
      }
    },
    openClassifyModal(dataset) {
      this.classifyTarget = dataset
      this.classifyOntologyId = ''
      this.classifyCategories = []
      this.classifySourceColumn = ''
      this.classifyPreview = []
      this.classifyProgress = 0
      this.classifyProgressText = ''
      this.showClassifyModal = true
    },
    closeClassifyModal() {
      this.showClassifyModal = false
      this.classifyTarget = null
      this.classifying = false
    },
    async loadOntologyCategories() {
      if (!this.classifyOntologyId) {
        this.classifyCategories = []
        return
      }
      try {
        const response = await categoryAPI.getByOntology(this.classifyOntologyId)
        this.classifyCategories = response.data
      } catch (error) {
        console.error('카테고리 로딩 실패:', error)
        this.classifyCategories = []
      }
    },
    async loadClassifyPreview() {
      if (!this.classifyTarget || !this.classifySourceColumn) {
        this.classifyPreview = []
        return
      }
      try {
        const response = await dataAPI.getClassificationPreview(
          this.classifyTarget.id,
          this.classifySourceColumn,
          5
        )
        this.classifyPreview = response.data.preview
      } catch (error) {
        console.error('미리보기 로딩 실패:', error)
        this.classifyPreview = []
      }
    },
    async runClassification() {
      if (!this.canRunClassification) return
      
      if (!confirm(`${this.classifyTarget.row_count.toLocaleString()}개 행을 분류하시겠습니까?\n이 작업은 시간이 걸릴 수 있습니다.`)) {
        return
      }
      
      this.classifying = true
      this.classifyProgress = 10
      this.classifyProgressText = '분류 시작...'
      
      try {
        this.classifyProgress = 30
        this.classifyProgressText = '데이터 분류 중...'
        
        const response = await dataAPI.classifyRows(
          this.classifyTarget.id,
          this.classifyOntologyId,
          this.classifySourceColumn,
          {
            resultColumn: this.classifyResultColumn || '분류_결과',
            confidenceColumn: this.classifyConfidenceColumn || '분류_신뢰도',
            batchSize: 5
          }
        )
        
        this.classifyProgress = 100
        this.classifyProgressText = '완료!'
        
        alert(`분류 완료!\n${response.data.total_processed}개 행이 분류되었습니다.`)
        
        // 데이터셋 새로고침
        await this.loadDatasets()
        
        // 현재 선택된 데이터셋이면 새로고침
        if (this.selectedDataset && this.selectedDataset.id === this.classifyTarget.id) {
          await this.loadDataRows()
        }
        
        this.closeClassifyModal()
      } catch (error) {
        console.error('분류 실패:', error)
        alert('분류에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.classifying = false
        this.classifyProgress = 0
      }
    },
    
    // ============ RAG 문서 업로드 메서드 ============
    triggerDocFileInput() {
      this.$refs.docFileInput.click()
    },
    handleDocFileSelect(event) {
      const files = Array.from(event.target.files)
      this.selectedDocs = [...this.selectedDocs, ...files]
    },
    handleDocDrop(event) {
      event.preventDefault()
      const files = Array.from(event.dataTransfer.files).filter(f => 
        f.name.endsWith('.pdf') || f.name.endsWith('.txt') || 
        f.name.endsWith('.docx') || f.name.endsWith('.md')
      )
      if (files.length > 0) {
        this.selectedDocs = [...this.selectedDocs, ...files]
      } else {
        alert('PDF, TXT, DOCX, MD 파일만 업로드 가능합니다.')
      }
    },
    removeDoc(index) {
      this.selectedDocs.splice(index, 1)
    },
    clearSelectedDocs() {
      this.selectedDocs = []
      if (this.$refs.docFileInput) {
        this.$refs.docFileInput.value = ''
      }
    },
    getDocIcon(filename) {
      const lower = filename.toLowerCase()
      if (lower.endsWith('.pdf')) return '📕'
      if (lower.endsWith('.docx')) return '📘'
      if (lower.endsWith('.txt')) return '📄'
      if (lower.endsWith('.md')) return '📝'
      return '📄'
    },
    formatFileSize(bytes) {
      if (bytes < 1024) return bytes + ' B'
      if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
      return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
    },
    async uploadDocuments() {
      if (this.selectedDocs.length === 0) return
      
      this.uploadingDocs = true
      try {
        const formData = new FormData()
        this.selectedDocs.forEach(file => {
          formData.append('files', file)
        })
        if (this.docDatasetName) {
          formData.append('name', this.docDatasetName)
        }
        
        const response = await dataAPI.uploadDocuments(formData, this.docDatasetName)
        
        let message = `${response.data.files_processed}/${response.data.total_files}개 파일이 업로드되었습니다.`
        if (response.data.errors && response.data.errors.length > 0) {
          message += '\n\n오류:\n' + response.data.errors.join('\n')
        }
        alert(message)
        
        this.clearSelectedDocs()
        this.docDatasetName = ''
        await this.loadDatasets()
      } catch (error) {
        console.error('문서 업로드 실패:', error)
        alert('문서 업로드에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.uploadingDocs = false
      }
    },
    
    // ============ RAG 구성 메서드 ============
    async openRAGModal(dataset) {
      this.ragTarget = dataset
      this.showRAGModal = true
      this.ragTab = 'setup'
      this.ragConfig = null
      this.aiKeyReview = null
      this.ragResponse = null
      this.queryHistory = []
      this.chunks = []
      this.enhancementResult = null
      this.enhancementProgress = 0
      
      await this.loadChunkStats()
      await this.loadChunks()
      await this.loadRAGConfig()
      await this.loadEnhancementCategories()
    },
    closeRAGModal() {
      this.showRAGModal = false
      this.ragTarget = null
      this.ragConfig = null
      this.chunkStats = null
      this.chunks = []
      this.aiKeyReview = null
      this.showAIKeyReview = false
      this.ragResponse = null
    },
    async loadRAGConfig() {
      if (!this.ragTarget) return
      try {
        const response = await ragAPI.getConfigs(this.ragTarget.id)
        if (response.data && response.data.length > 0) {
          this.ragConfig = response.data[0]
          // 벡터 DB가 자동으로 동기화되었는지 확인
          console.log('RAG 구성 로드:', {
            vector_store_id: this.ragConfig.vector_store_id,
            status: this.ragConfig.status
          })
          // 저장된 리뷰는 로드하지 않음 (플래시 방식)
          this.aiKeyReview = null
          this.showAIKeyReview = false
          if (this.ragConfig.ontology_id) {
            this.ragOntologyId = this.ragConfig.ontology_id
            await this.loadEnhancementCategories()
          }
        }
      } catch (error) {
        console.error('RAG 구성 로딩 실패:', error)
      }
    },
    async saveRAGConfig() {
      if (!this.ragTarget) return
      try {
        const response = await ragAPI.createConfig({
          dataset_id: this.ragTarget.id,
          name: `RAG_${this.ragTarget.name}`,
          chunk_size: this.chunkSize,
          chunk_overlap: this.chunkOverlap,
          ontology_id: this.ragOntologyId || null
        })
        this.ragConfig = response.data
        // ragOntologyId도 업데이트
        if (this.ragConfig.ontology_id) {
          this.ragOntologyId = this.ragConfig.ontology_id
        }
        alert('RAG 구성이 생성되었습니다.')
      } catch (error) {
        console.error('RAG 구성 저장 실패:', error)
        alert('RAG 구성 저장에 실패했습니다.')
      }
    },
    async updateRAGConfigOntology() {
      if (!this.ragConfig) return
      try {
        const response = await ragAPI.updateConfig(this.ragConfig.id, {
          ontology_id: this.ragOntologyId || null
        })
        this.ragConfig = response.data
        await this.loadEnhancementCategories()
      } catch (error) {
        console.error('온톨로지 업데이트 실패:', error)
        alert('온톨로지 업데이트에 실패했습니다.')
      }
    },
    async loadChunkStats() {
      if (!this.ragTarget) return
      try {
        const response = await dataAPI.getChunkStats(this.ragTarget.id)
        this.chunkStats = response.data
      } catch (error) {
        console.error('청크 통계 로딩 실패:', error)
        this.chunkStats = null
      }
    },
    async loadChunks() {
      if (!this.ragTarget) return
      try {
        const response = await dataAPI.getChunks(this.ragTarget.id, 1, 10)
        // enhanced_content도 함께 포함되도록 처리
        this.chunks = (response.data.chunks || []).map(chunk => ({
          ...chunk,
          enhanced_content: chunk.enhanced_content || null
        }))
      } catch (error) {
        console.error('청크 로딩 실패:', error)
        this.chunks = []
      }
    },
    async runChunking() {
      if (!this.ragTarget) return
      
      this.chunking = true
      try {
        const response = await dataAPI.chunkDocuments(
          this.ragTarget.id,
          this.chunkSize,
          this.chunkOverlap
        )
        alert(response.data.message)
        await this.loadChunkStats()
        await this.loadChunks()
        
        // RAG config 업데이트 또는 생성
        if (!this.ragConfig) {
          await this.saveRAGConfig()
        }
      } catch (error) {
        console.error('청크 분할 실패:', error)
        alert('청크 분할에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.chunking = false
      }
    },
    async runChunkClassification() {
      if (!this.ragTarget || !this.ragOntologyId) return
      
      this.classifyingChunks = true
      try {
        const response = await dataAPI.classifyChunks(
          this.ragTarget.id,
          this.ragOntologyId,
          5
        )
        alert(response.data.message)
        await this.loadChunkStats()
        await this.loadChunks()
      } catch (error) {
        console.error('청크 분류 실패:', error)
        alert('청크 분류에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.classifyingChunks = false
      }
    },
    
    // ============ 벡터 DB ============
    async createVectorStore() {
      if (!this.ragConfig) {
        await this.saveRAGConfig()
      }
      if (!this.ragConfig) return
      
      this.vectorizing = true
      try {
        const response = await ragAPI.vectorize(this.ragConfig.id)
        alert(response.data.message)
        await this.loadRAGConfig()
      } catch (error) {
        console.error('벡터화 실패:', error)
        alert('벡터화에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.vectorizing = false
      }
    },
    
    // ============ AI Key (가이드) ============
    async toggleAIKeyReview() {
      // 이미 열려있으면 닫기
      if (this.showAIKeyReview) {
        this.showAIKeyReview = false
        this.aiKeyReview = null
        return
      }
      
      // 키를 누를 때마다 항상 새로운 분석 실행 (플래시 방식)
      await this.runAIKeyReview()
    },
    
    async runAIKeyReview() {
      if (!this.ragConfig) {
        await this.saveRAGConfig()
      }
      if (!this.ragConfig) return
      
      // 현재 페이지의 정보만 사용하여 실시간 평가
      this.aiKeyLoading = true
      this.showAIKeyReview = false
      this.aiKeyReview = null
      
      try {
        // 항상 새로운 분석 실행 (저장된 리뷰 사용 안 함)
        const response = await ragAPI.aiReview(this.ragConfig.id)
        this.aiKeyReview = response.data
        this.showAIKeyReview = true
      } catch (error) {
        console.error('AI 리뷰 실패:', error)
        alert('AI 리뷰에 실패했습니다.')
        this.showAIKeyReview = false
      } finally {
        this.aiKeyLoading = false
      }
    },
    getScoreGrade(score) {
      if (score >= 80) return 'excellent'
      if (score >= 60) return 'good'
      if (score >= 40) return 'fair'
      return 'poor'
    },
    getRAGStatusLabel(status) {
      const labels = {
        'created': '생성됨',
        'chunked': '청크 완료',
        'classified': '분류 완료',
        'vectorized': '벡터화 완료',
        'ready': '준비 완료'
      }
      return labels[status] || status
    },
    
    // ============ RAG Query ============
    switchRAGMode(mode) {
      // 모드 전환 시 이전 데이터 초기화
      this.ragQueryMode = mode
      this.ragResponse = null
      this.ragGraphNodes = []
      this.ragGraphLinks = []
      this.ragNodePositions = {}
      this.ragSelectedNode = null
      this.ragSelectedNodeChunks = []
      this.ragHoveredNode = null
      this.ragHoveredLink = null
      this.ragSelectedLink = null
      this.ragGraphViewMode = 'graph'
      // 시뮬레이션도 정리
      if (this.ragSimulation) {
        this.ragSimulation.stop()
        this.ragSimulation = null
      }
    },
    
    async executeRAGQuery() {
      if (!this.ragConfig || !this.ragQuery) return
      
      this.ragQuerying = true
      this.ragResponse = null
      this.ragGraphNodes = []
      this.ragGraphLinks = []
      this.ragNodePositions = {}
      this.ragSelectedNode = null
      this.ragSelectedNodeChunks = []
      try {
        const response = await ragAPI.query(
          this.ragConfig.id,
          this.ragQuery,
          this.ragQueryMode,
          5
        )
        this.ragResponse = response.data
        
        // 온톨로지 모드일 때 그래프 데이터 생성
        if (this.ragQueryMode === 'ontology' && this.ragResponse.retrieved_chunks) {
          this.buildRAGGraph()
        }
      } catch (error) {
        console.error('RAG 쿼리 실패:', error)
        alert('RAG 쿼리에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.ragQuerying = false
      }
    },
    getAPIBaseURL() {
      return import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000' : window.location.origin)
    },
    getRequestExample() {
      if (!this.ragConfig) return ''
      return JSON.stringify({
        rag_config_id: this.ragConfig.id,
        query: "예시 질문을 입력하세요",
        mode: this.ragQueryMode,
        top_k: 5
      }, null, 2)
    },
    getResponseExample() {
      return JSON.stringify({
        answer: "검색된 문서를 기반으로 생성된 답변입니다.",
        retrieved_chunks: [
          {
            chunk_id: 1,
            content: "검색된 청크 내용...",
            score: 0.85,
            category: "카테고리명 (온톨로지 모드일 때만)"
          }
        ],
        latency_ms: 1234
      }, null, 2)
    },
    getCurlExample() {
      if (!this.ragConfig) return ''
      const baseURL = this.getAPIBaseURL()
      return `curl -X POST "${baseURL}/api/rag/query" \\
  -H "Content-Type: application/json" \\
  -d '{
    "rag_config_id": ${this.ragConfig.id},
    "query": "검색할 질문",
    "mode": "${this.ragQueryMode}",
    "top_k": 5
  }'`
    },
    
    // RAG 그래프 데이터 생성
    buildRAGGraph() {
      if (!this.ragResponse || !this.ragResponse.retrieved_chunks) return
      
      const chunks = this.ragResponse.retrieved_chunks
      const nodes = []
      const links = []
      const categoryMap = new Map()
      
      // 중앙 쿼리 노드 추가
      const queryNodeId = 'query'
      nodes.push({
        id: queryNodeId,
        name: '쿼리',
        type: 'query',
        depth: 0,
        chunkCount: 0
      })
      
      // 청크에서 카테고리 추출 및 노드 생성
      chunks.forEach((chunk, idx) => {
        if (!chunk.category_id || !chunk.category_name) return
        
        const catId = `cat_${chunk.category_id}`
        const depth = chunk.depth || 1
        
        if (!categoryMap.has(catId)) {
          categoryMap.set(catId, {
            id: catId,
            name: chunk.category_name,
            type: 'category',
            depth: depth,
            chunkCount: 0,
            similarity: 0,
            relationType: chunk.relation_type || null
          })
        }
        
        const node = categoryMap.get(catId)
        node.chunkCount++
        if (chunk.similarity > node.similarity) {
          node.similarity = chunk.similarity
        }
        
        // 쿼리에서 직접 검색된 경우 (depth 1)
        if (depth === 1) {
          links.push({
            source: queryNodeId,
            target: catId,
            type: 'direct',
            similarity: chunk.similarity
          })
        }
      })
      
      // 관련 카테고리 정보로 추가 링크 생성
      if (this.ragResponse.related_categories) {
        this.ragResponse.related_categories.forEach(relCat => {
          const catId = `cat_${relCat.category_id}`
          const fromCatId = relCat.from_category_id ? `cat_${relCat.from_category_id}` : null
          
          // 관련 카테고리도 노드로 추가 (아직 없으면)
          if (!categoryMap.has(catId)) {
            categoryMap.set(catId, {
              id: catId,
              name: relCat.category_name,
              type: 'category',
              depth: relCat.depth || 2,
              chunkCount: 0,
              similarity: 0,
              relationType: relCat.relation_type || null
            })
          }
          
          // from_category_id가 있으면 링크 생성
          if (fromCatId && categoryMap.has(fromCatId)) {
            links.push({
              source: fromCatId,
              target: catId,
              type: relCat.relation_type || 'relates_to',
              similarity: 0.5 // 관련 카테고리는 기본 유사도
            })
          } else if (fromCatId && fromCatId === queryNodeId) {
            // 쿼리에서 직접 연결된 경우
            links.push({
              source: queryNodeId,
              target: catId,
              type: 'direct',
              similarity: 0.5
            })
          }
        })
      }
      
      // 노드 배열로 변환
      this.ragGraphNodes = Array.from(categoryMap.values())
      
      // 중복 링크 제거 및 정리
      const linkMap = new Map()
      links.forEach(link => {
        const key = `${link.source}-${link.target}`
        if (!linkMap.has(key) || linkMap.get(key).similarity < link.similarity) {
          linkMap.set(key, link)
        }
      })
      this.ragGraphLinks = Array.from(linkMap.values())
      
      // 그래프 레이아웃 계산
      this.$nextTick(() => {
        this.runRAGGraphSimulation()
      })
    },
    
    // RAG 그래프 시뮬레이션 실행
    runRAGGraphSimulation() {
      const nodes = [{ id: 'query', name: '쿼리' }, ...this.ragGraphNodes]
      const links = this.ragGraphLinks
      
      if (nodes.length === 0) {
        this.ragNodePositions = {}
        return
      }
      
      const centerX = this.ragGraphWidth / 2
      const centerY = this.ragGraphHeight / 2
      
      // 노드 데이터 준비 - 원형으로 초기 배치
      const simNodes = nodes.map((n, i) => {
        if (n.id === 'query') {
          return { id: n.id, x: centerX, y: centerY, fixed: true }
        }
        const angle = (2 * Math.PI * (i - 1)) / (nodes.length - 1)
        const radius = Math.min(this.ragGraphWidth, this.ragGraphHeight) * 0.35
        return {
          id: n.id,
          x: centerX + radius * Math.cos(angle),
          y: centerY + radius * Math.sin(angle)
        }
      })
      
      // 링크 데이터 준비
      const nodeMap = {}
      simNodes.forEach(n => nodeMap[n.id] = n)
      
      const simLinks = links.map(l => ({
        source: nodeMap[l.source] || l.source,
        target: nodeMap[l.target] || l.target
      })).filter(l => l.source && l.target && l.source.id && l.target.id)
      
      // 기존 시뮬레이션 정지
      if (this.ragSimulation) {
        this.ragSimulation.stop()
      }
      
      // 노드 수에 따라 반발력 조절 - Compass처럼 더 넓게 퍼지도록
      const nodeCount = nodes.length
      const repelStrength = -1500 - (nodeCount * 20)
      const collisionRadius = Math.max(30, 60 - nodeCount * 0.2)
      const linkDistance = Math.max(100, 200 - nodeCount * 0.5)
      
      // D3 Force Simulation 생성
      this.ragSimulation = d3Force.forceSimulation(simNodes)
        .force('charge', d3Force.forceManyBody()
          .strength(repelStrength)
          .distanceMin(50)
          .distanceMax(800))
        .force('collision', d3Force.forceCollide()
          .radius(collisionRadius)
          .strength(1)
          .iterations(3))
        .force('link', d3Force.forceLink(simLinks)
          .id(d => d.id)
          .distance(linkDistance)
          .strength(0.2))
        .force('center', d3Force.forceCenter(centerX, centerY).strength(0.03))
        .force('x', d3Force.forceX(centerX).strength(0.01))
        .force('y', d3Force.forceY(centerY).strength(0.01))
        .alphaDecay(0.01)
        .velocityDecay(0.3)
      
      // 시뮬레이션 실행
      for (let i = 0; i < 500; i++) {
        this.ragSimulation.tick()
      }
      this.ragSimulation.stop()
      
      // 최종 위치 저장 (고정)
      const newPositions = {}
      const margin = 60
      
      simNodes.forEach(node => {
        let x = Math.max(margin, Math.min(this.ragGraphWidth - margin, node.x))
        let y = Math.max(margin, Math.min(this.ragGraphHeight - margin, node.y))
        
        // 중앙 영역 회피 (쿼리 노드 영역)
        if (node.id !== 'query') {
          const dx = x - centerX
          const dy = y - centerY
          const dist = Math.sqrt(dx * dx + dy * dy)
          const minDist = 100
          
          if (dist < minDist && dist > 0) {
            const pushFactor = minDist / dist
            x = centerX + dx * pushFactor
            y = centerY + dy * pushFactor
          }
        }
        
        // 정수 좌표로 저장하여 부드러운 렌더링
        newPositions[node.id] = { 
          x: Math.round(x), 
          y: Math.round(y) 
        }
      })
      
      this.ragNodePositions = newPositions
      
      // 시뮬레이션 완전히 정지 및 제거하여 재실행 방지
      if (this.ragSimulation) {
        this.ragSimulation.stop()
        this.ragSimulation.on('tick', null)
        this.ragSimulation = null
      }
      
      // 강제 업데이트
      this.$forceUpdate()
    },
    
    // RAG 그래프 헬퍼 메서드 - Compass와 동일한 방식
    getRAGNodePosition(nodeId) {
      // 저장된 위치가 있으면 사용
      if (this.ragNodePositions[nodeId]) {
        return this.ragNodePositions[nodeId]
      }
      // 폴백: 중앙 위치
      return { 
        x: Math.round(this.ragGraphWidth / 2), 
        y: Math.round(this.ragGraphHeight / 2) 
      }
    },
    
    getRAGNodeRadius(node) {
      // 호버 시에도 크기 변경하지 않도록 고정
      const baseRadius = 25
      const chunkBonus = Math.min(node.chunkCount * 3, 15)
      return baseRadius + chunkBonus
    },
    
    getRAGNodeColor(node) {
      if (node.type === 'query') return '#667eea'
      const depth = node.depth || 1
      const colors = {
        1: '#3498db',
        2: '#9b59b6',
        3: '#e74c3c'
      }
      return colors[depth] || '#95a5a6'
    },
    
    getRAGNodeStroke(node) {
      // Compass와 동일한 로직
      if (this.ragSelectedNode && this.ragSelectedNode.id === node.id) {
        return '#667eea'
      }
      if (this.ragHoveredNode === node.id) {
        return '#ffd700'
      }
      return 'white'
    },
    
    getRAGNodeStrokeWidth(node) {
      // Compass와 동일한 로직
      if (this.ragSelectedNode && this.ragSelectedNode.id === node.id) {
        return 4
      }
      if (this.ragHoveredNode === node.id) {
        return 4
      }
      return 2
    },
    
    truncateRAGLabel(label, maxLength) {
      if (!label) return ''
      if (label.length <= maxLength) return label
      return label.substring(0, maxLength) + '...'
    },
    
    startRAGNodeDrag(event, node) {
      // 드래그 시작 시 시뮬레이션이 실행 중이면 완전히 정지
      if (this.ragSimulation) {
        this.ragSimulation.stop()
        this.ragSimulation.on('tick', null)
        this.ragSimulation = null
      }
      
      event.preventDefault()
      this.ragDraggingNode = node.id
      
      const startPos = this.getRAGNodePosition(node.id)
      const startMouse = {
        x: event.clientX,
        y: event.clientY
      }
      
      const onMouseMove = (e) => {
        if (this.ragDraggingNode === node.id) {
          const dx = (e.clientX - startMouse.x) / this.ragZoom
          const dy = (e.clientY - startMouse.y) / this.ragZoom
          
          const margin = 60
          const x = Math.round(Math.max(margin, Math.min(this.ragGraphWidth - margin, startPos.x + dx)))
          const y = Math.round(Math.max(margin, Math.min(this.ragGraphHeight - margin, startPos.y + dy)))
          
          // 위치 직접 업데이트 (시뮬레이션 없이, 정수 좌표로)
          this.ragNodePositions[node.id] = { x, y }
          this.$forceUpdate()
        }
      }
      
      const onMouseUp = () => {
        this.ragDraggingNode = null
        document.removeEventListener('mousemove', onMouseMove)
        document.removeEventListener('mouseup', onMouseUp)
      }
      
      document.addEventListener('mousemove', onMouseMove)
      document.addEventListener('mouseup', onMouseUp)
    },
    
    getRAGDepthColor(depth) {
      const colors = {
        1: '#3498db',
        2: '#9b59b6',
        3: '#e74c3c'
      }
      return colors[depth] || '#95a5a6'
    },
    
    getRAGLinkPath(link) {
      const source = this.getRAGNodePosition(link.source)
      const target = this.getRAGNodePosition(link.target)
      return `M ${source.x} ${source.y} L ${target.x} ${target.y}`
    },
    
    getRAGLinkColor(link) {
      if (link.type === 'direct') return '#3498db'
      const colors = {
        'causes': '#e74c3c',
        'relates_to': '#95a5a6',
        'leads_to': '#3498db',
        'prevents': '#27ae60'
      }
      return colors[link.type] || '#667eea'
    },
    
    getRAGLinkLabel(type) {
      const labels = {
        'direct': '직접 연결',
        'causes': '원인',
        'relates_to': '관련됨',
        'leads_to': '이끌어냄',
        'prevents': '방지함'
      }
      return labels[type] || type
    },
    
    getRAGLinkWidth(link) {
      const baseWidth = 2
      const similarityBonus = (link.similarity || 0) * 3
      return baseWidth + similarityBonus
    },
    
    async selectRAGNode(node) {
      this.ragSelectedNode = node
      
      // 해당 카테고리의 청크 목록 가져오기
      if (this.ragResponse && this.ragResponse.retrieved_chunks) {
        const categoryId = parseInt(node.id.replace('cat_', ''))
        // 카테고리 ID로 필터링하고, 유사도 순으로 정렬
        const filteredChunks = this.ragResponse.retrieved_chunks.filter(chunk => {
          return chunk.category_id === categoryId
        })
        // 유사도가 높은 순으로 정렬
        this.ragSelectedNodeChunks = filteredChunks.sort((a, b) => {
          return (b.similarity || 0) - (a.similarity || 0)
        })
      } else {
        this.ragSelectedNodeChunks = []
      }
    },
    
    async loadQueryHistory() {
      if (!this.ragConfig) return
      try {
        const response = await ragAPI.getHistory(this.ragConfig.id, 20)
        this.queryHistory = response.data
      } catch (error) {
        console.error('히스토리 로딩 실패:', error)
        this.queryHistory = []
      }
    },
    
    formatDate(dateStr) {
      const date = new Date(dateStr)
      return date.toLocaleString('ko-KR')
    },
    
    // ============ RAG 콘텐츠 강화 ============
    async loadEnhancementCategories() {
      if (!this.ragOntologyId) {
        this.enhancementCategories = []
        return
      }
      try {
        const response = await categoryAPI.getByOntology(this.ragOntologyId)
        this.enhancementCategories = response.data.categories || []
      } catch (error) {
        console.error('카테고리 로딩 실패:', error)
        this.enhancementCategories = []
      }
    },
    
    async runChunkEnhancement() {
      if (!this.ragConfig || !this.ragTarget) return
      
      if (this.enhancementScope === 'category' && !this.enhancementCategoryId) {
        alert('카테고리를 선택해주세요.')
        return
      }
      
      this.enhancingChunks = true
      this.enhancementProgress = 0
      this.enhancementResult = null
      
      try {
        const response = await ragAPI.enhanceChunks({
          rag_config_id: this.ragConfig.id,
          mode: this.enhancementMode,
          scope: this.enhancementScope,
          category_id: this.enhancementCategoryId || null,
          batch_size: this.enhancementBatchSize
        })
        
        // 진행 상황 업데이트 (폴링)
        const checkProgress = async () => {
          try {
            const progressResponse = await ragAPI.getEnhancementProgress(this.ragConfig.id)
            const progress = progressResponse.data
            
            this.enhancementProgress = progress.progress_percent || 0
            this.enhancementProgressText = progress.status_text || ''
            
            if (progress.status === 'completed') {
              this.enhancementResult = {
                processed: progress.processed || 0,
                success: progress.success || 0,
                failed: progress.failed || 0
              }
              this.enhancingChunks = false
              this.enhancementProgress = 100
              // 청크 목록 즉시 새로고침
              await this.loadChunks()
              await this.loadChunkStats()
              alert(`강화 완료!\n처리: ${this.enhancementResult.processed}개, 성공: ${this.enhancementResult.success}개`)
            } else if (progress.status === 'failed') {
              this.enhancingChunks = false
              alert('강화 중 오류가 발생했습니다.')
            } else {
              setTimeout(checkProgress, 1000)
            }
          } catch (error) {
            console.error('진행 상황 확인 실패:', error)
            setTimeout(checkProgress, 2000)
          }
        }
        
        setTimeout(checkProgress, 500)
        
      } catch (error) {
        console.error('청크 강화 실패:', error)
        alert('청크 강화에 실패했습니다: ' + (error.response?.data?.detail || error.message))
        this.enhancingChunks = false
        this.enhancementProgress = 0
      }
    }
  }
}
</script>

<style scoped>
.data-management {
  padding: 2rem 0;
}

.page-header {
  margin-bottom: 2rem;
}

.page-header h2 {
  font-size: 2rem;
  color: #333;
  margin-bottom: 0.5rem;
}

.page-header p {
  color: #666;
  font-size: 1.1rem;
}

.content-container {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.card {
  background: white;
  border-radius: 10px;
  padding: 2rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.card h3 {
  margin-bottom: 1.5rem;
  color: #333;
  font-size: 1.5rem;
}

/* 업로드 영역 */
.upload-area {
  border: 2px dashed #667eea;
  border-radius: 10px;
  padding: 3rem;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  background: #f8f9fa;
}

.upload-area:hover {
  background: #e9ecef;
  border-color: #764ba2;
}

.upload-content {
  pointer-events: none;
}

.upload-icon {
  font-size: 3rem;
  margin-bottom: 1rem;
}

.upload-hint {
  font-size: 0.9rem;
  color: #999;
  margin-top: 0.5rem;
}

.selected-file {
  margin-top: 1rem;
  display: flex;
  gap: 1rem;
  align-items: center;
  flex-wrap: wrap;
}

.dataset-name-input {
  flex: 1;
  min-width: 200px;
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 5px;
}

/* 데이터셋 목록 */
.datasets-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.dataset-item {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 1rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  transition: all 0.3s;
}

.dataset-item:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  transform: translateY(-2px);
}

.dataset-info h4 {
  margin: 0 0 0.5rem 0;
  color: #333;
}

.dataset-meta {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  font-size: 0.9rem;
  color: #666;
}

.dataset-actions {
  display: flex;
  gap: 0.5rem;
}

/* 테이블 뷰 (빅쿼리 스타일) */
.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.table-controls {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.row-count {
  color: #666;
  font-size: 0.9rem;
}

.table-container {
  overflow-x: auto;
}

.table-wrapper {
  overflow-x: auto;
  max-height: 600px;
  overflow-y: auto;
  border: 1px solid #e0e0e0;
  border-radius: 5px;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
  background: white;
}

.data-table thead {
  position: sticky;
  top: 0;
  background: #f8f9fa;
  z-index: 10;
}

.data-table th {
  padding: 0.75rem;
  text-align: left;
  font-weight: 600;
  color: #333;
  border-bottom: 2px solid #dee2e6;
  white-space: nowrap;
}

.table-header-cell {
  background: #f8f9fa;
  border-right: 1px solid #dee2e6;
}

.row-number {
  background: #f8f9fa;
  color: #666;
  font-weight: 500;
  text-align: center;
  min-width: 60px;
  position: sticky;
  left: 0;
  z-index: 5;
}

.data-table tbody tr {
  border-bottom: 1px solid #e9ecef;
  transition: background-color 0.2s;
}

.data-table tbody tr:hover {
  background-color: #f8f9fa;
}

.data-table td {
  padding: 0.75rem;
  border-right: 1px solid #e9ecef;
  white-space: nowrap;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.data-table td.row-number {
  background: #f8f9fa;
  position: sticky;
  left: 0;
  z-index: 4;
  font-weight: 500;
  color: #666;
}

/* 페이지네이션 */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-top: 1.5rem;
  padding: 1rem;
}

.page-info {
  color: #666;
  font-size: 0.9rem;
}

.btn {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 5px;
  font-size: 1rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: #6c757d;
  color: white;
}

.btn-secondary:hover:not(:disabled) {
  background: #5a6268;
}

.btn-danger {
  background: #dc3545;
  color: white;
}

.btn-danger:hover:not(:disabled) {
  background: #c82333;
}

.btn-small {
  padding: 0.5rem 1rem;
  font-size: 0.9rem;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.loading {
  text-align: center;
  padding: 2rem;
  color: #666;
}

.empty-state {
  text-align: center;
  padding: 3rem;
  color: #999;
}

/* 분류 버튼 */
.btn-classify {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-classify:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

/* 분류 모달 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 12px;
  width: 90%;
  max-width: 600px;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.classify-modal {
  max-width: 650px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem 2rem;
  border-bottom: 1px solid #e0e0e0;
}

.modal-header h3 {
  margin: 0;
  font-size: 1.4rem;
  color: #333;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.8rem;
  cursor: pointer;
  color: #999;
  padding: 0;
  line-height: 1;
}

.close-btn:hover {
  color: #333;
}

.modal-body {
  padding: 2rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  padding: 1.5rem 2rem;
  border-top: 1px solid #e0e0e0;
  background: #f8f9fa;
  border-radius: 0 0 12px 12px;
}

.classify-info {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  border-left: 4px solid #667eea;
}

.classify-info p {
  margin: 0.25rem 0;
  color: #555;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-group label {
  font-weight: 600;
  color: #333;
  font-size: 0.95rem;
}

.form-select,
.form-input {
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 1rem;
  transition: border-color 0.2s;
}

.form-select:focus,
.form-input:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.form-row {
  display: flex;
  gap: 1rem;
}

.form-group.half {
  flex: 1;
}

.category-preview {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.category-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.category-tag {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0.35rem 0.75rem;
  border-radius: 20px;
  font-size: 0.85rem;
}

.preview-section {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.preview-list {
  background: #f8f9fa;
  border-radius: 8px;
  max-height: 150px;
  overflow-y: auto;
}

.preview-item {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #e9ecef;
}

.preview-item:last-child {
  border-bottom: none;
}

.preview-index {
  font-weight: 600;
  color: #667eea;
  font-size: 0.85rem;
  min-width: 35px;
}

.preview-text {
  color: #555;
  font-size: 0.9rem;
  line-height: 1.4;
  word-break: break-word;
}

.progress-section {
  margin-top: 0.5rem;
}

.progress-bar {
  height: 8px;
  background: #e0e0e0;
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
  transition: width 0.3s ease;
}

.progress-text {
  margin-top: 0.5rem;
  font-size: 0.9rem;
  color: #666;
  text-align: center;
}

/* ========== 업로드 탭 ========== */
.upload-tabs {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
  border-bottom: 2px solid #e0e0e0;
  padding-bottom: 0.5rem;
}

.tab-btn {
  padding: 0.75rem 1.5rem;
  border: none;
  background: none;
  font-size: 1rem;
  font-weight: 500;
  color: #666;
  cursor: pointer;
  border-radius: 8px 8px 0 0;
  transition: all 0.2s;
}

.tab-btn:hover {
  background: #f0f0f0;
  color: #333;
}

.tab-btn.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.upload-section h3 {
  margin-bottom: 0.5rem;
}

.section-desc {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 1rem;
}

/* ========== 문서 업로드 ========== */
.selected-docs {
  margin-top: 1rem;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 1rem;
}

.docs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  font-weight: 500;
}

.docs-list {
  max-height: 200px;
  overflow-y: auto;
  margin-bottom: 1rem;
}

.doc-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem;
  background: #f8f9fa;
  border-radius: 6px;
  margin-bottom: 0.5rem;
}

.doc-icon {
  font-size: 1.2rem;
}

.doc-name {
  flex: 1;
  font-size: 0.9rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.doc-size {
  font-size: 0.8rem;
  color: #666;
}

.btn-remove {
  background: none;
  border: none;
  color: #dc3545;
  font-size: 1.2rem;
  cursor: pointer;
  padding: 0 0.5rem;
}

.btn-remove:hover {
  color: #a71d2a;
}

.docs-actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.docs-actions .dataset-name-input {
  flex: 1;
}

/* ========== RAG 모달 ========== */
.rag-modal {
  max-width: 700px;
}

.rag-info {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 8px;
  border-left: 4px solid #667eea;
}

.rag-info p {
  margin: 0.25rem 0;
  color: #555;
}

.chunk-stats {
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  padding: 1rem;
}

.chunk-stats h4 {
  margin: 0 0 1rem 0;
  font-size: 1rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1rem;
}

.stat-item {
  text-align: center;
  padding: 0.75rem;
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border-radius: 8px;
}

.stat-value {
  display: block;
  font-size: 1.5rem;
  font-weight: 700;
  color: #667eea;
}

.stat-label {
  font-size: 0.85rem;
  color: #666;
}

.chunk-config,
.chunk-classify {
  background: #f8f9fa;
  border-radius: 10px;
  padding: 1.25rem;
}

.chunk-config h4,
.chunk-classify h4 {
  margin: 0 0 1rem 0;
  font-size: 1rem;
}

.btn-full {
  width: 100%;
  margin-top: 1rem;
}

.chunk-preview {
  border: 1px solid #e0e0e0;
  border-radius: 10px;
  padding: 1rem;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.preview-header h4 {
  margin: 0;
  font-size: 1rem;
}

.chunk-list {
  max-height: 300px;
  overflow-y: auto;
}

.chunk-item {
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 0.75rem;
  margin-bottom: 0.5rem;
}

.chunk-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
  font-size: 0.85rem;
}

.chunk-index {
  background: #667eea;
  color: white;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  font-weight: 600;
}

.chunk-source {
  color: #666;
  flex: 1;
}

.chunk-category {
  background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%);
  color: white;
  padding: 0.2rem 0.6rem;
  border-radius: 12px;
  font-size: 0.8rem;
}

.chunk-content {
  font-size: 0.9rem;
  color: #333;
  line-height: 1.5;
  max-height: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: pre-wrap;
}

.chunk-content.has-enhanced {
  opacity: 0.6;
  font-size: 0.85rem;
  border-top: 1px solid #e0e0e0;
  padding-top: 0.5rem;
  margin-top: 0.5rem;
}

.chunk-enhanced-badge {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0.2rem 0.6rem;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
}

.chunk-enhanced-content {
  margin-bottom: 0.75rem;
  padding: 0.75rem;
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f0fe 100%);
  border-radius: 8px;
  border-left: 3px solid #667eea;
}

.enhanced-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #667eea;
  margin-bottom: 0.5rem;
}

.chunk-enhanced-content .chunk-content {
  max-height: none;
  opacity: 1;
  color: #333;
  font-size: 0.9rem;
}

.no-data {
  text-align: center;
  color: #999;
  padding: 1rem;
}

/* RAG 버튼 */
.btn-rag {
  background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%);
  color: white;
}

.btn-rag:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(243, 156, 18, 0.4);
}

/* 스피닝 애니메이션 */
.spinning {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* ========== RAG 모달 확장 ========== */
.rag-modal.large {
  max-width: 900px;
  max-height: 90vh;
}

.rag-tabs {
  display: flex;
  gap: 0.5rem;
  margin-left: auto;
  margin-right: 1rem;
}

.rag-tabs .tab {
  padding: 0.5rem 1rem;
  border: none;
  background: #f0f0f0;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;
}

.rag-tabs .tab:hover:not(:disabled) {
  background: #e0e0e0;
}

.rag-tabs .tab.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.rag-tabs .tab:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.status-created { color: #999; }
.status-chunked { color: #f39c12; }
.status-classified { color: #3498db; }
.status-vectorized { color: #9b59b6; }
.status-ready { color: #27ae60; font-weight: bold; }

/* AI Key 섹션 */
.ai-key-section {
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border-radius: 12px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}

.ai-key-section .section-header-right {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  margin-bottom: 1rem;
}

/* 온톨로지 선택 섹션 */
.ontology-select-section {
  background: #f8f9fa;
  border-radius: 10px;
  padding: 1.25rem;
  margin-bottom: 1rem;
}

.ontology-select-section h4 {
  margin: 0 0 1rem 0;
}

.form-hint {
  font-size: 0.85rem;
  color: #666;
  margin-top: 0.5rem;
  margin-bottom: 0;
}

/* 온톨로지 관리와 동일한 Key 버튼 스타일 */
.btn-review {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 1rem;
}

.btn-review:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.4);
}

/* 배의 키 아이콘 스타일 */
.key-btn {
  position: relative;
}

.key-icon {
  width: 20px;
  height: 20px;
  display: block;
  transition: transform 0.3s ease-out;
  flex-shrink: 0;
}

.key-label {
  font-size: 0.9rem;
  white-space: nowrap;
}

/* 회전 애니메이션 */
@keyframes key-spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(720deg);
  }
}

.spinning-effect {
  animation: key-spin 1.5s cubic-bezier(0.25, 1, 0.5, 1) forwards;
}

.key-btn.is-active {
  color: #42b983;
}

.key-btn.is-active .key-icon {
  color: #42b983;
}

/* 인사이트 결과 박스 */
.insight-box {
  margin-top: 1rem;
  padding: 1rem;
  background: #f8f9ff;
  border-radius: 10px;
  border-left: 4px solid #667eea;
}

.insight-box h4 {
  margin: 0 0 0.75rem 0;
  font-size: 0.95rem;
  color: #667eea;
}

.ai-review-result {
  display: flex;
  gap: 1.5rem;
}

.review-score {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.score-circle {
  width: 70px;
  height: 70px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: white;
}

.score-circle.excellent { background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%); }
.score-circle.good { background: linear-gradient(135deg, #3498db 0%, #2980b9 100%); }
.score-circle.fair { background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%); }
.score-circle.poor { background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%); }

.score-value {
  font-size: 1.5rem;
  font-weight: bold;
}

.score-label {
  font-size: 0.75rem;
}

.score-info {
  display: flex;
  flex-direction: column;
}

.score-info .grade {
  font-size: 1.25rem;
  font-weight: bold;
  color: #333;
}

.score-info .suitability {
  font-size: 0.9rem;
  color: #666;
}

.review-details {
  flex: 1;
}

.review-details .summary {
  margin: 0 0 0.75rem 0;
  color: #333;
  line-height: 1.5;
}

.recommendations {
  font-size: 0.9rem;
}

.recommendations ul {
  margin: 0.5rem 0 0 0;
  padding-left: 1.25rem;
}

.recommendations li {
  margin-bottom: 0.25rem;
  color: #555;
}

/* 벡터 DB 섹션 */
.vector-db-section {
  background: #f8f9fa;
  border-radius: 10px;
  padding: 1.25rem;
  margin-top: 1rem;
}

.vector-db-section h4 {
  margin: 0 0 1rem 0;
}

.vector-status {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.75rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.9rem;
}

.vector-status.ready {
  background: #d4edda;
  color: #155724;
}

.btn-vector {
  background: linear-gradient(135deg, #9b59b6 0%, #8e44ad 100%);
  color: white;
}

.btn-vector:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(155, 89, 182, 0.4);
}

/* RAG Query 섹션 */
.rag-query-section {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.query-mode-selector {
  background: #f8f9fa;
  padding: 1rem;
  border-radius: 10px;
}

.mode-header-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.5rem;
}

.mode-selector-left {
  flex: 1;
}

.query-mode-selector label {
  font-weight: 600;
  margin-bottom: 0.5rem;
  display: block;
}

.mode-buttons {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.btn-api-export {
  padding: 0.5rem 1rem;
  font-size: 0.9rem;
  white-space: nowrap;
  margin-left: 1rem;
}

.mode-btn {
  padding: 0.75rem 1.5rem;
  border: 2px solid #ddd;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.mode-btn:hover:not(:disabled) {
  border-color: #667eea;
}

.mode-btn.active {
  border-color: #667eea;
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
}

.mode-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.mode-desc {
  font-size: 0.85rem;
  color: #666;
  margin: 0;
}

/* API 사용법 안내 슬라이드 패널 */
.api-usage-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.3);
  z-index: 1999;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.api-usage-slide-panel {
  position: fixed;
  top: 0;
  right: 0;
  width: 500px;
  max-width: 90vw;
  height: 100vh;
  background: white;
  box-shadow: -4px 0 20px rgba(0, 0, 0, 0.15);
  z-index: 2000;
  display: flex;
  flex-direction: column;
  animation: slideInRightAPI 0.3s ease-out;
  overflow-y: auto;
}

@keyframes slideInRightAPI {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.slide-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 2px solid #f0f0f0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  position: sticky;
  top: 0;
  z-index: 10;
}

.slide-panel-header h4 {
  margin: 0;
  font-size: 1.2rem;
}

.btn-close-small {
  background: rgba(255, 255, 255, 0.2);
  border: none;
  color: white;
  font-size: 1.5rem;
  cursor: pointer;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.btn-close-small:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: rotate(90deg);
}

.slide-panel-content {
  padding: 1.5rem;
  flex: 1;
}

.api-endpoint-section,
.api-request-section,
.api-response-section,
.api-params-section,
.api-curl-section {
  margin-bottom: 2rem;
}

.api-endpoint-section h5,
.api-request-section h5,
.api-response-section h5,
.api-params-section h5,
.api-curl-section h5 {
  margin: 0 0 0.75rem 0;
  font-size: 1rem;
  color: #333;
  font-weight: 600;
}

.code-block {
  background: #f8f9fa;
  border: 1px solid #e9ecef;
  border-radius: 8px;
  padding: 1rem;
  overflow-x: auto;
  font-family: 'Courier New', monospace;
  font-size: 0.85rem;
  line-height: 1.5;
}

.code-block code {
  color: #e83e8c;
  background: transparent;
  padding: 0;
}

.code-block pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  color: #333;
}

.params-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 0.5rem;
}

.params-table th,
.params-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #e9ecef;
}

.params-table th {
  background: #f8f9fa;
  font-weight: 600;
  color: #495057;
}

.params-table td code {
  background: #f8f9fa;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-size: 0.85rem;
  color: #e83e8c;
}

.query-input-section {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
}

.query-input {
  flex: 1;
  padding: 1rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 1rem;
  resize: vertical;
}

.query-input:focus {
  outline: none;
  border-color: #667eea;
}

.rag-response {
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 12px;
  overflow: hidden;
}

.rag-graph-view {
  margin-top: 1.5rem;
  border-top: 1px solid #e0e0e0;
  padding-top: 1rem;
}

.graph-view-toggle {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.toggle-btn {
  padding: 0.5rem 1rem;
  border: 1px solid #ddd;
  background: white;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;
}

.toggle-btn:hover {
  background: #f8f9fa;
  border-color: #667eea;
}

.toggle-btn.active {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.rag-graph-container {
  width: 100%;
  min-height: 500px;
  height: 500px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  background: #fafbfc;
  overflow: hidden;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.rag-graph-svg {
  width: 100%;
  height: 100%;
  cursor: move;
}

.rag-node-group {
  cursor: pointer;
  transition: transform 0.2s;
}

.rag-node-group:hover {
  transform: scale(1.1);
}

.rag-node-circle {
  transition: all 0.2s;
}

.rag-node-label {
  pointer-events: none;
  font-weight: 500;
  user-select: none;
}

.rag-link-line {
  transition: stroke-width 0.2s, stroke-opacity 0.2s;
}

.link-hitarea {
  cursor: pointer;
}

.link-label-visible {
  font-size: 11px;
  font-weight: 600;
  pointer-events: none;
  user-select: none;
}

.center-query {
  pointer-events: none;
}

.center-glow {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 0.3;
  }
  50% {
    opacity: 0.5;
  }
}

.center-node {
  filter: drop-shadow(0 2px 4px rgba(0,0,0,0.2));
}

.center-label {
  pointer-events: none;
  user-select: none;
}

.depth-badge {
  filter: drop-shadow(0 1px 2px rgba(0,0,0,0.2));
}

.depth-text {
  pointer-events: none;
  user-select: none;
}

.depth-badge-list {
  display: inline-block;
  padding: 0.2rem 0.5rem;
  background: #9b59b6;
  color: white;
  border-radius: 4px;
  font-size: 0.75rem;
  margin-left: 0.5rem;
}

/* RAG 노드 스타일 - Compass와 동일 */
.rag-node-group {
  cursor: grab;
}

.rag-node-group:active {
  cursor: grabbing;
}

.rag-node-group.dragging {
  cursor: grabbing;
}

.rag-node-group.dragging .rag-node-circle {
  filter: drop-shadow(0 8px 20px rgba(0,0,0,0.3));
}

/* 노드 하이라이트 (싱글 클릭) */
.rag-node-group.highlighted .rag-node-circle {
  stroke: #ffd700;
  stroke-width: 4px;
  filter: drop-shadow(0 0 10px rgba(255, 215, 0, 0.6));
}

/* 노드 선택됨 (더블 클릭, 패널 열림) */
.rag-node-group.selected .rag-node-circle {
  stroke: #667eea;
  stroke-width: 4px;
  filter: drop-shadow(0 0 15px rgba(102, 126, 234, 0.7));
}

.rag-node-circle {
  transition: r 0.2s ease-out, stroke-width 0.2s, filter 0.2s;
  filter: drop-shadow(0 2px 4px rgba(0,0,0,0.15));
}

.rag-node-label {
  fill: white;
  font-weight: 600;
  pointer-events: none;
  text-shadow: 0 1px 2px rgba(0,0,0,0.5);
  transition: font-size 0.2s;
}

.center-title {
  font-weight: bold;
  pointer-events: none;
  user-select: none;
}

.center-count {
  pointer-events: none;
  user-select: none;
}

.center-circle {
  filter: drop-shadow(0 2px 4px rgba(0,0,0,0.1));
}

.rag-node-detail-panel {
  position: absolute;
  top: 20px;
  right: 20px;
  width: 450px;
  max-height: 70vh;
  background: white;
  border: 2px solid #667eea;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.2);
  z-index: 1000;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: slideInRight 0.3s ease-out;
}

@keyframes slideInRight {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #667eea;
  color: white;
}

.detail-header h4 {
  margin: 0;
  font-size: 1.1rem;
}

.close-btn {
  background: none;
  border: none;
  color: white;
  font-size: 1.5rem;
  cursor: pointer;
  padding: 0;
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background 0.2s;
}

.close-btn:hover {
  background: rgba(255,255,255,0.2);
}

.detail-content {
  padding: 1rem;
  overflow-y: auto;
  flex: 1;
}

.chunk-summary {
  padding-bottom: 1rem;
  border-bottom: 2px solid #e9ecef;
  margin-bottom: 1rem;
}

.chunk-count {
  margin: 0 0 0.5rem 0;
  font-weight: bold;
  color: #667eea;
  font-size: 1rem;
}

.category-info {
  margin: 0;
  color: #666;
  font-size: 0.9rem;
}

.no-chunks {
  text-align: center;
  padding: 2rem;
  color: #999;
  font-style: italic;
}

.depth-badge-panel {
  display: inline-block;
  padding: 0.2rem 0.5rem;
  background: #9b59b6;
  color: white;
  border-radius: 4px;
  font-size: 0.75rem;
  margin-left: 0.5rem;
}

.chunk-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.chunk-item {
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
  border-left: 3px solid #667eea;
  margin-bottom: 0.5rem;
  transition: transform 0.2s, box-shadow 0.2s;
}

.chunk-item:hover {
  transform: translateX(4px);
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.chunk-header {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}

.chunk-header .similarity {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0.25rem 0.6rem;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: bold;
  box-shadow: 0 2px 4px rgba(102, 126, 234, 0.3);
}

.chunk-header .source {
  color: #666;
  font-size: 0.85rem;
  background: #e9ecef;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
}

.chunk-content {
  color: #333;
  font-size: 0.9rem;
  line-height: 1.6;
  word-break: break-word;
}

.response-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #f8f9fa;
  border-bottom: 1px solid #e0e0e0;
}

.response-header h4 {
  margin: 0;
}

.latency {
  background: #e0e0e0;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
}

.response-answer {
  padding: 1.25rem;
  line-height: 1.7;
  white-space: pre-wrap;
}

.related-categories {
  padding: 0 1.25rem 1.25rem;
  border-top: 1px solid #e0e0e0;
  margin-top: 1rem;
  padding-top: 1rem;
}

.related-categories h5 {
  margin: 0 0 0.75rem 0;
  font-size: 0.95rem;
}

.category-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.related-cat {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0.35rem 0.75rem;
  border-radius: 15px;
  font-size: 0.85rem;
}

.retrieved-chunks {
  border-top: 1px solid #e0e0e0;
  margin-top: 1rem;
}

.retrieved-chunks h5 {
  margin: 0;
  padding: 1rem 1.25rem;
  background: #f8f9fa;
}

.retrieved-list {
  max-height: 300px;
  overflow-y: auto;
}

.retrieved-item {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid #eee;
}

.retrieved-header {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.similarity {
  background: #27ae60;
  color: white;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  font-weight: 600;
}

.category {
  background: #3498db;
  color: white;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
}

.from-related {
  background: #f39c12;
  color: white;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
}

.retrieved-content {
  font-size: 0.9rem;
  color: #555;
  line-height: 1.5;
}

/* 히스토리 */
.rag-history-section {
  max-height: 500px;
  overflow-y: auto;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.history-item {
  background: #f8f9fa;
  border-radius: 10px;
  padding: 1rem;
}

.history-header {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
  font-size: 0.85rem;
}

.mode-badge {
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-weight: 500;
}

.mode-badge.basic {
  background: #e0e0e0;
  color: #333;
}

.mode-badge.ontology {
  background: #667eea;
  color: white;
}

.timestamp {
  color: #999;
}

.history-query {
  font-weight: 500;
  margin-bottom: 0.5rem;
}

.history-response {
  color: #555;
  font-size: 0.9rem;
  line-height: 1.5;
}

/* 체크리스트 스타일 */
.checklist-section {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #e0e0e0;
}

.checklist-section h5 {
  margin: 0 0 0.75rem 0;
  font-size: 0.95rem;
  color: #667eea;
}

.checklist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0.75rem;
  margin-top: 0.5rem;
}

.checklist-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem;
  border-radius: 6px;
  background: #f8f9fa;
  font-size: 0.9rem;
}

.checklist-item.checked {
  background: #e8f5e9;
}

.check-icon {
  font-size: 1rem;
  flex-shrink: 0;
}

/* 데이터 보강/예시 섹션 */
.augmentation-section,
.examples-section,
.strengths-section,
.weaknesses-section,
.ontology-recommendation {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #e0e0e0;
}

.augmentation-section h5,
.examples-section h5,
.strengths-section h5,
.weaknesses-section h5,
.ontology-recommendation h5 {
  margin: 0 0 0.5rem 0;
  font-size: 0.95rem;
}

.augmentation-section h5 { color: #f39c12; }
.examples-section h5 { color: #3498db; }
.strengths-section h5 { color: #27ae60; }
.weaknesses-section h5 { color: #e74c3c; }
.ontology-recommendation h5 { color: #9b59b6; }

.augmentation-section ul,
.examples-section ul,
.strengths-section ul,
.weaknesses-section ul {
  margin: 0.5rem 0 0 0;
  padding-left: 1.25rem;
}

.augmentation-section li,
.examples-section li,
.strengths-section li,
.weaknesses-section li {
  margin-bottom: 0.25rem;
  color: #555;
}

.ontology-recommendation p {
  margin: 0.5rem 0 0 0;
  color: #555;
  line-height: 1.5;
}

/* 모드 경고 */
.mode-warning {
  margin-top: 0.75rem;
  padding: 0.75rem;
  background: #fff3cd;
  border-left: 4px solid #ffc107;
  border-radius: 4px;
  font-size: 0.85rem;
  color: #856404;
}

/* RAG 콘텐츠 강화 섹션 */
.chunk-enhancement-section {
  background: linear-gradient(135deg, #f8f9ff 0%, #e8f0fe 100%);
  border-radius: 12px;
  padding: 1.5rem;
  margin-top: 1rem;
  border: 1px solid #e0e7ff;
}

.chunk-enhancement-section h4 {
  margin: 0 0 0.5rem 0;
  color: #667eea;
}

.section-desc {
  font-size: 0.9rem;
  color: #666;
  margin: 0 0 1rem 0;
}

.enhancement-options {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin-bottom: 1rem;
}

.btn-enhance {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.btn-enhance:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.enhancement-progress {
  margin-top: 1rem;
  padding: 1rem;
  background: white;
  border-radius: 8px;
}

.enhancement-progress .progress-bar {
  width: 100%;
  height: 8px;
  background: #e0e0e0;
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 0.5rem;
}

.enhancement-progress .progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 0.9rem;
  color: #666;
  margin: 0;
  text-align: center;
}

.enhancement-result {
  margin-top: 1rem;
  padding: 1rem;
  background: #e8f5e9;
  border-radius: 8px;
  border-left: 4px solid #27ae60;
}

.enhancement-result h5 {
  margin: 0 0 0.75rem 0;
  color: #27ae60;
}

.result-stats {
  display: flex;
  gap: 1rem;
  font-size: 0.9rem;
}

.result-stats span {
  padding: 0.25rem 0.75rem;
  background: white;
  border-radius: 4px;
  color: #555;
}
</style>
