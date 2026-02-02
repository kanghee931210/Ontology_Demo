<template>
  <div class="ontology-management">
    <!-- 온톨로지 생성 화면 (전체 화면) -->
    <div v-if="showCreateForm" class="create-ontology-screen">
      <div class="create-container">
        <div class="create-header">
          <h2>새 온톨로지 생성</h2>
          <button @click="closeCreateForm" class="btn-close-large">×</button>
        </div>
        <form @submit.prevent="createOntology" class="create-form">
          <div class="form-group">
            <label for="ontology-name">온톨로지명 *</label>
            <input
              id="ontology-name"
              v-model="newOntology.name"
              type="text"
              placeholder="예: 고객 문의, 제품 관련, 서비스 관련 등"
              required
              autofocus
              class="large-input"
            />
          </div>
          <div class="form-group">
            <label for="ontology-description">설명</label>
            <textarea
              id="ontology-description"
              v-model="newOntology.description"
              placeholder="온톨로지에 대한 설명을 입력하세요"
              rows="6"
              class="large-textarea"
            ></textarea>
          </div>
          <div class="form-actions">
            <button type="button" @click="closeCreateForm" class="btn btn-secondary btn-large">
              취소
            </button>
            <button type="submit" class="btn btn-primary btn-large" :disabled="creating">
              {{ creating ? '생성 중...' : '온톨로지 생성' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 온톨로지 목록 화면 -->
    <div v-else-if="!selectedOntology" class="ontologies-list-view">
      <div class="page-header">
        <h2>온톨로지 관리</h2>
        <p>데이터를 분류할 온톨로지를 정의하세요</p>
      </div>

      <div class="content-container">
        <div class="card ontologies-list-card">
          <div class="list-header">
            <div class="header-title-section">
              <h3>등록된 온톨로지</h3>
              <span class="count-badge">{{ ontologies.length }}</span>
            </div>
            <button @click="showCreateForm = true" class="btn btn-primary btn-create">
              <span class="btn-icon">✨</span>
              <span>새 온톨로지 생성</span>
            </button>
          </div>
          <div v-if="loading" class="loading">
            <div class="loading-spinner"></div>
            <p>로딩 중...</p>
          </div>
          <div v-else-if="ontologies.length === 0" class="empty-state">
            <div class="empty-icon">📋</div>
            <h4>등록된 온톨로지가 없습니다</h4>
            <p>"새 온톨로지 생성" 버튼을 클릭하여 온톨로지를 추가하세요.</p>
          </div>
          <div v-else class="ontologies-grid">
            <div
              v-for="ontology in ontologies"
              :key="ontology.id"
              class="ontology-card"
              @click="selectOntology(ontology)"
            >
              <div class="card-glow"></div>
              <div class="card-content">
                <div class="card-header">
                  <h4 class="ontology-name">{{ ontology.name }}</h4>
                  <div class="ontology-badge" v-if="ontology.description">
                    <span class="badge-item">📝</span>
                  </div>
                </div>
                <div class="card-footer">
                  <div class="ontology-meta">
                    <span v-if="ontology.description" class="meta-item">
                      <span class="meta-icon">💬</span>
                      설명 있음
                    </span>
                  </div>
                  <div class="card-actions" @click.stop>
                    <button @click.stop="openClassifyTest(ontology)" class="action-btn test-btn" title="분류 테스트">
                      <span>🔍</span>
                    </button>
                    <button @click.stop="editOntology(ontology)" class="action-btn edit-btn" title="수정">
                      <span>✏️</span>
                    </button>
                    <button @click.stop="deleteOntology(ontology.id)" class="action-btn delete-btn" title="삭제">
                      <span>🗑️</span>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 카테고리 관리 화면 (온톨로지 선택 시) -->
    <div v-else class="categories-management-view">
      <div class="view-header">
        <button @click="backToOntologies" class="back-button">
          ← 온톨로지 목록으로
        </button>
        <div class="ontology-info">
          <h2>{{ selectedOntology.name }}</h2>
          <p v-if="selectedOntology.description">{{ selectedOntology.description }}</p>
        </div>
      </div>

      <div class="content-container">
        <!-- 카테고리 목록 -->
        <div class="card categories-list-card">
          <div class="list-header">
            <div class="header-title-section">
              <h3>카테고리</h3>
              <span class="count-badge">{{ categories.length }}</span>
            </div>
            <div class="header-actions-group">
              <button @click="loadFromDeck" class="btn btn-secondary btn-small" :disabled="loadingCategories">
                <span class="btn-icon">📊</span>
                <span>데크에서 불러오기</span>
              </button>
              <button 
                @click="reviewAllCategories" 
                class="btn btn-review btn-small key-btn"
                :disabled="reviewingAll || categories.length === 0"
                :class="{ 'is-active': reviewingAll }"
              >
                <svg
                  :class="{ 'spinning-effect': reviewingAll }"
                  class="key-icon"
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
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
                <span class="key-label">{{ reviewingAll ? '검토 중...' : '키' }}</span>
              </button>
              <button @click="showCategoryCreateForm = true" class="btn btn-primary btn-create">
                <span class="btn-icon">➕</span>
                <span>카테고리 추가</span>
              </button>
            </div>
          </div>
          <div v-if="loadingCategories" class="loading">
            <div class="loading-spinner"></div>
            <p>로딩 중...</p>
          </div>
          <div v-else-if="categories.length === 0" class="empty-state">
            <div class="empty-icon">📁</div>
            <h4>등록된 카테고리가 없습니다</h4>
            <p>"카테고리 추가" 버튼을 클릭하여 카테고리를 추가하세요.</p>
          </div>
          <div v-else class="categories-grid">
            <div
              v-for="category in categories"
              :key="category.id"
              class="category-card"
              @click="viewCategoryDetail(category)"
            >
              <div class="card-glow"></div>
              <div class="card-content">
                <div class="card-header">
                  <h4 class="category-name">{{ category.name }}</h4>
                  <div class="category-badge" v-if="category.description || (category.examples && category.examples.length > 0)">
                    <span v-if="category.description" class="badge-item">📝</span>
                    <span v-if="category.examples && category.examples.length > 0" class="badge-item">
                      📚 {{ category.examples.length }}
                    </span>
                  </div>
                </div>
                <div class="card-footer">
                  <div class="category-meta">
                    <span v-if="category.description" class="meta-item">
                      <span class="meta-icon">💬</span>
                      설명 있음
                    </span>
                    <span v-if="category.examples && category.examples.length > 0" class="meta-item">
                      <span class="meta-icon">📋</span>
                      예시 {{ category.examples.length }}개
                    </span>
                  </div>
                  <div class="card-actions" @click.stop>
                    <button @click.stop="editCategory(category)" class="action-btn edit-btn" title="수정">
                      <span>✏️</span>
                    </button>
                    <button @click.stop="deleteCategory(category.id)" class="action-btn delete-btn" title="삭제">
                      <span>🗑️</span>
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 카테고리 생성 모달 -->
    <div v-if="showCategoryCreateForm" class="modal-overlay" @click="closeCategoryCreateForm">
      <div class="modal" @click.stop>
        <h3>카테고리 추가</h3>
        <form @submit.prevent="createCategory" class="category-form">
          <div class="form-group">
            <label for="category-name">카테고리명 *</label>
            <input
              id="category-name"
              v-model="newCategory.name"
              type="text"
              placeholder="예: 환불 요청, 배송 문의, 제품 불만 등"
              required
              autofocus
            />
          </div>
          <div class="form-actions">
            <button type="button" @click="closeCategoryCreateForm" class="btn btn-secondary">
              취소
            </button>
            <button type="submit" class="btn btn-primary">생성</button>
          </div>
        </form>
      </div>
    </div>

    <!-- 카테고리 상세/수정 모달 -->
    <div v-if="selectedCategory" class="modal-overlay" @click="closeCategoryDetail">
      <div class="modal large-modal" @click.stop>
        <div class="modal-header">
          <h3>{{ selectedCategory.name }}</h3>
          <div class="header-actions">
            <button
              type="button"
              @click="reviewCategory"
              class="btn btn-small btn-review key-btn"
              :disabled="reviewing"
              :class="{ 'is-active': reviewing }"
            >
              <svg
                :class="{ 'spinning-effect': reviewing }"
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
              <span class="key-label">{{ reviewing ? '검토 중...' : '키' }}</span>
            </button>
            <button @click="closeCategoryDetail" class="btn-close">×</button>
          </div>
        </div>
        <form @submit.prevent="updateCategory" class="category-form">
          <div class="form-group">
            <label>카테고리명 *</label>
            <input v-model="selectedCategory.name" type="text" required />
          </div>
          
          <div class="form-group">
            <label>설명</label>
            <div class="input-with-button">
              <textarea
                v-model="selectedCategory.description"
                rows="3"
                placeholder="카테고리에 대한 설명을 입력하세요"
              ></textarea>
              <button
                type="button"
                @click="generateDescriptionForEdit"
                class="btn btn-small btn-ai"
                :disabled="generatingDescription"
              >
                {{ generatingDescription ? '생성 중...' : '✨ 설명 생성' }}
              </button>
            </div>
          </div>
          
          <!-- 예시 관리 섹션 -->
          <div class="examples-section">
            <div class="examples-header">
              <label>예시</label>
              <button
                type="button"
                @click="generateExamplesForEdit"
                class="btn btn-small btn-secondary"
                :disabled="generatingExamples"
              >
                {{ generatingExamples ? '생성 중...' : '📝 자동 예시 생성' }}
              </button>
            </div>
            
            <div v-if="selectedCategory.examples && selectedCategory.examples.length > 0" class="examples-list">
              <div v-for="(example, idx) in selectedCategory.examples" :key="idx" class="example-item-editable">
                <input
                  v-model="selectedCategory.examples[idx]"
                  type="text"
                  class="example-input"
                  placeholder="예시를 입력하세요"
                />
                <button type="button" @click="removeExampleFromEdit(idx)" class="btn-remove">×</button>
              </div>
            </div>
            
            <div class="add-example-form">
              <input
                v-model="newExampleForEdit"
                type="text"
                placeholder="새 예시를 입력하세요"
                class="example-input"
                @keyup.enter="addManualExampleForEdit"
              />
              <button type="button" @click="addManualExampleForEdit" class="btn btn-small btn-primary">추가</button>
            </div>
          </div>

          <div class="modal-actions">
            <button type="button" @click="closeCategoryDetail" class="btn btn-secondary">
              닫기
            </button>
            <button type="submit" class="btn btn-primary">저장</button>
          </div>
        </form>
      </div>
    </div>

    <!-- 온톨로지 수정 모달 -->
    <div v-if="editingOntology" class="modal-overlay" @click="closeEditOntology">
      <div class="modal" @click.stop>
        <h3>온톨로지 수정</h3>
        <form @submit.prevent="updateOntology" class="category-form">
          <div class="form-group">
            <label>온톨로지명 *</label>
            <input v-model="editingOntology.name" type="text" required />
          </div>
          <div class="form-group">
            <label>설명</label>
            <textarea
              v-model="editingOntology.description"
              rows="4"
              placeholder="온톨로지에 대한 설명을 입력하세요"
            ></textarea>
          </div>
          <div class="modal-actions">
            <button type="button" @click="closeEditOntology" class="btn btn-secondary">
              취소
            </button>
            <button type="submit" class="btn btn-primary">저장</button>
          </div>
        </form>
      </div>
    </div>

    <!-- 키 검토 결과 모달 -->
    <div v-if="reviewResult" class="modal-overlay" @click="closeReviewResult">
      <div class="modal review-modal" @click.stop>
        <div class="modal-header">
          <h3>키 검토 결과: {{ reviewResult.category_name }}</h3>
          <button @click="closeReviewResult" class="btn-close">×</button>
        </div>
        
        <div class="review-content">
          <!-- 전체 점수 -->
          <div class="score-section">
            <div class="score-circle" :class="getScoreClass(reviewResult.overall_score)">
              <div class="score-value">{{ Math.round(reviewResult.overall_score * 100) }}</div>
              <div class="score-label">점</div>
            </div>
            <p class="score-summary">{{ reviewResult.summary }}</p>
          </div>

          <!-- 제안 사항 -->
          <div class="suggestions-section">
            <h4>개선 제안</h4>
            <div v-if="reviewResult.suggestions.length === 0" class="no-suggestions">
              <p>현재 카테고리는 잘 구성되어 있습니다! 추가 개선 사항이 없습니다.</p>
            </div>
            <div v-else class="suggestions-list">
              <div
                v-for="(suggestion, idx) in reviewResult.suggestions"
                :key="idx"
                class="suggestion-item"
                :class="`priority-${suggestion.priority}`"
              >
                <div class="suggestion-header">
                  <span class="suggestion-type">{{ getSuggestionTypeLabel(suggestion.type) }}</span>
                  <span class="suggestion-priority" :class="`priority-${suggestion.priority}`">
                    {{ getPriorityLabel(suggestion.priority) }}
                  </span>
                </div>
                <p class="suggestion-message">{{ suggestion.message }}</p>
                <p v-if="suggestion.recommendation" class="suggestion-recommendation">
                  💡 {{ suggestion.recommendation }}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button @click="closeReviewResult" class="btn btn-primary">확인</button>
        </div>
      </div>
    </div>

    <!-- 전체 키 검토 결과 모달 -->
    <div v-if="reviewAllResult" class="modal-overlay" @click="closeReviewAllResult">
      <div class="modal review-modal large-modal" @click.stop>
        <div class="modal-header">
          <h3>키 검토 결과: {{ selectedOntology?.name }}</h3>
          <button @click="closeReviewAllResult" class="btn-close">×</button>
        </div>
        
        <div class="review-content">
          <!-- 전체 점수 -->
          <div class="score-section">
            <div class="score-circle" :class="getScoreClass(reviewAllResult.overall_score)">
              <div class="score-value">{{ Math.round(reviewAllResult.overall_score * 100) }}</div>
              <div class="score-label">점</div>
            </div>
            <p class="score-summary">{{ reviewAllResult.summary }}</p>
          </div>

          <!-- 카테고리별 점수 (있는 경우) -->
          <div v-if="reviewAllResult.category_scores && Object.keys(reviewAllResult.category_scores).length > 0" class="category-scores-section">
            <h4>카테고리별 점수</h4>
            <div class="category-scores-list">
              <div
                v-for="(score, categoryName) in reviewAllResult.category_scores"
                :key="categoryName"
                class="category-score-item clickable"
                @click="navigateToCategory(categoryName)"
              >
                <span class="category-score-name">{{ categoryName }}</span>
                <span class="category-score-value" :class="getScoreClass(score)">
                  {{ Math.round(score * 100) }}점
                </span>
              </div>
            </div>
          </div>

          <!-- 제안 사항 -->
          <div class="suggestions-section">
            <h4>개선 제안</h4>
            <div v-if="reviewAllResult.suggestions.length === 0" class="no-suggestions">
              <p>현재 카테고리들이 잘 구성되어 있습니다! 추가 개선 사항이 없습니다.</p>
            </div>
            <div v-else class="suggestions-list">
              <div
                v-for="(suggestion, idx) in reviewAllResult.suggestions"
                :key="idx"
                class="suggestion-item"
                :class="`priority-${suggestion.priority}`"
              >
                <div class="suggestion-header">
                  <span class="suggestion-type">{{ getSuggestionTypeLabel(suggestion.type) }}</span>
                  <span class="suggestion-priority" :class="`priority-${suggestion.priority}`">
                    {{ getPriorityLabel(suggestion.priority) }}
                  </span>
                </div>
                <p class="suggestion-message">{{ suggestion.message }}</p>
                <p v-if="suggestion.recommendation" class="suggestion-recommendation">
                  💡 {{ suggestion.recommendation }}
                </p>
              </div>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button @click="closeReviewAllResult" class="btn btn-primary">확인</button>
        </div>
      </div>
    </div>

    <!-- 분류 테스트 모달 -->
    <div v-if="showClassifyTestModal" class="modal-overlay" @click="closeClassifyTestModal">
      <div class="modal classify-test-modal" @click.stop>
        <div class="modal-header">
          <h3>🔍 분류 테스트: {{ classifyTestOntology?.name }}</h3>
          <button @click="closeClassifyTestModal" class="btn-close">×</button>
        </div>
        <div class="modal-body">
          <div v-if="classifyTestCategories.length === 0" class="warning-box">
            <p>⚠️ 이 온톨로지에 카테고리가 없습니다. 먼저 카테고리를 추가해주세요.</p>
          </div>
          <div v-else>
            <div class="form-group">
              <label>분류할 텍스트 입력</label>
              <textarea
                v-model="classifyTestText"
                placeholder="분류할 텍스트를 입력하세요..."
                rows="6"
                class="classify-textarea"
              ></textarea>
            </div>
            <div class="form-group">
              <label>사용 가능한 카테고리 ({{ classifyTestCategories.length }}개)</label>
              <div class="category-tags-preview">
                <span
                  v-for="cat in classifyTestCategories"
                  :key="cat.id"
                  class="category-tag-preview"
                  :class="{ 'active': classifyTestResult && classifyTestResult.category === cat.name }"
                >
                  {{ cat.name }}
                </span>
              </div>
            </div>
            <button
              @click="runClassifyTest"
              class="btn btn-primary btn-full"
              :disabled="!classifyTestText.trim() || classifyingTest"
            >
              {{ classifyingTest ? '분류 중...' : '🔍 분류하기' }}
            </button>
            
            <div v-if="classifyTestResult" class="classify-result-box">
              <h4>분류 결과</h4>
              <div class="result-content">
                <div class="result-category">
                  <span class="result-label">카테고리:</span>
                  <span class="result-value" :class="getScoreClass(classifyTestResult.confidence_score / 100)">
                    {{ classifyTestResult.category }}
                  </span>
                </div>
                <div class="result-confidence">
                  <span class="result-label">신뢰도:</span>
                  <span class="result-value" :class="getScoreClass(classifyTestResult.confidence_score / 100)">
                    {{ classifyTestResult.confidence_score }}점
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div class="modal-actions">
          <button @click="closeClassifyTestModal" class="btn btn-secondary">닫기</button>
        </div>
      </div>
    </div>

    <!-- 데크에서 불러오기 슬라이드 패널 -->
    <div v-if="showDeckDrawer" class="drawer-overlay" @click="closeDeckDrawer">
      <div class="drawer-panel" @click.stop>
        <div class="drawer-header">
          <h3>📊 데크에서 불러오기</h3>
          <button @click="closeDeckDrawer" class="btn-close">×</button>
        </div>
        
        <div class="drawer-content">
          <!-- 데이터셋 선택 -->
          <div class="drawer-section">
            <label class="section-label">1. 데이터셋 선택</label>
            <div v-if="deckLoading && !selectedDataset" class="loading-inline">
              <div class="loading-spinner-small"></div>
              <span>데이터셋 목록 로딩 중...</span>
            </div>
            <div v-else class="dataset-list">
              <div
                v-for="dataset in deckDatasets"
                :key="dataset.id"
                class="dataset-item"
                :class="{ 'selected': selectedDataset?.id === dataset.id }"
                @click="selectDeckDataset(dataset)"
              >
                <div class="dataset-info">
                  <span class="dataset-name">{{ dataset.name }}</span>
                  <span class="dataset-meta">{{ dataset.row_count }}행 × {{ dataset.column_count }}열</span>
                </div>
                <span v-if="selectedDataset?.id === dataset.id" class="check-mark">✓</span>
              </div>
            </div>
          </div>
          
          <!-- 컬럼 선택 -->
          <div v-if="selectedDataset" class="drawer-section">
            <label class="section-label">2. 컬럼 매핑</label>
            
            <div class="column-mapping">
              <div class="mapping-row">
                <label>카테고리 컬럼 (필수)</label>
                <select v-model="selectedCategoryColumn" class="column-select">
                  <option value="">컬럼을 선택하세요</option>
                  <option v-for="col in selectedDataset.columns" :key="col" :value="col">
                    {{ col }}
                  </option>
                </select>
                <p class="mapping-hint">이 컬럼의 고유 값들이 카테고리명이 됩니다</p>
              </div>
              
              <div class="mapping-row">
                <label>예시 데이터 컬럼 (다중 선택 가능)</label>
                <div class="checkbox-column-list">
                  <label 
                    v-for="col in selectedDataset.columns" 
                    :key="col" 
                    class="checkbox-item"
                    :class="{ 'disabled': col === selectedCategoryColumn }"
                  >
                    <input 
                      type="checkbox" 
                      :value="col" 
                      v-model="selectedLabelColumns"
                      :disabled="col === selectedCategoryColumn"
                    />
                    <span>{{ col }}</span>
                    <span v-if="col === selectedCategoryColumn" class="disabled-hint">(카테고리)</span>
                  </label>
                </div>
                <p class="mapping-hint">선택한 컬럼들의 값이 각 카테고리의 예시로 추가됩니다</p>
              </div>
              
              <div class="mapping-row ai-option">
                <label class="checkbox-label-main">
                  <input type="checkbox" v-model="autoGenerateDescription" />
                  <span class="checkbox-text">
                    <strong>✨ AI 설명 자동 생성</strong>
                    <small>카테고리명과 예시를 기반으로 LLM이 설명을 자동 생성합니다</small>
                  </span>
                </label>
              </div>
            </div>
          </div>
          
          <!-- 미리보기 -->
          <div v-if="selectedDataset && deckPreviewRows.length > 0" class="drawer-section">
            <label class="section-label">3. 데이터 미리보기</label>
            <div class="preview-table-container">
              <table class="preview-table">
                <thead>
                  <tr>
                    <th 
                      v-for="col in selectedDataset.columns" 
                      :key="col"
                      :class="{
                        'highlight-category': col === selectedCategoryColumn,
                        'highlight-label': selectedLabelColumns.includes(col)
                      }"
                    >
                      {{ col }}
                      <span v-if="col === selectedCategoryColumn" class="column-badge category">카테고리</span>
                      <span v-if="selectedLabelColumns.includes(col)" class="column-badge label">예시</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(row, idx) in deckPreviewRows" :key="idx">
                    <td 
                      v-for="col in selectedDataset.columns" 
                      :key="col"
                      :class="{
                        'highlight-category': col === selectedCategoryColumn,
                        'highlight-label': selectedLabelColumns.includes(col)
                      }"
                    >
                      {{ getPreviewValue(row, col) }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p class="preview-note">* 처음 10개 행만 미리보기로 표시됩니다</p>
          </div>
        </div>
        
        <div class="drawer-footer">
          <div v-if="importProgress" class="import-progress">
            <div class="loading-spinner-small"></div>
            <span>{{ importProgress }}</span>
          </div>
          <div class="footer-buttons">
            <button @click="closeDeckDrawer" class="btn btn-secondary" :disabled="deckImporting">취소</button>
            <button 
              @click="importFromDeck" 
              class="btn btn-primary"
              :disabled="!selectedDataset || !selectedCategoryColumn || deckImporting"
            >
              {{ deckImporting ? '처리 중...' : '카테고리 생성' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ontologyAPI, categoryAPI, dataAPI, classifyAPI } from '../services/api'

export default {
  name: 'CategoryManagement',
  data() {
    return {
      ontologies: [],
      categories: [],
      loading: false,
      loadingCategories: false,
      showCreateForm: false,
      showCategoryCreateForm: false,
      selectedOntology: null,
      selectedCategory: null,
      editingOntology: null,
      newOntology: {
        name: '',
        description: ''
      },
      newCategory: {
        name: ''
      },
      generatingDescription: false,
      generatingExamples: false,
      newExampleForEdit: '',
      reviewing: false,
      reviewingAll: false,
      reviewResult: null,
      reviewAllResult: null,
      creating: false,
      datasets: [],
      // 데크 불러오기 슬라이드 패널
      showDeckDrawer: false,
      deckLoading: false,
      deckDatasets: [],
      selectedDataset: null,
      selectedCategoryColumn: '',
      selectedLabelColumns: [],  // 다중 선택
      autoGenerateDescription: true,  // AI 설명 자동 생성
      deckPreviewRows: [],
      deckImporting: false,
      importProgress: '',  // 진행 상황 표시
      // 분류 테스트
      showClassifyTestModal: false,
      classifyTestOntology: null,
      classifyTestCategories: [],
      classifyTestText: '',
      classifyingTest: false,
      classifyTestResult: null
    }
  },
  mounted() {
    this.loadOntologies()
  },
  methods: {
    async loadOntologies() {
      this.loading = true
      try {
        const response = await ontologyAPI.getAll()
        this.ontologies = response.data
      } catch (error) {
        console.error('온톨로지 로딩 실패:', error)
        alert('온톨로지를 불러오는데 실패했습니다.')
      } finally {
        this.loading = false
      }
    },
    async loadCategories() {
      if (!this.selectedOntology) return
      
      this.loadingCategories = true
      try {
        const response = await categoryAPI.getByOntology(this.selectedOntology.id)
        this.categories = response.data.map(cat => ({
          ...cat,
          examples: cat.examples || []
        }))
      } catch (error) {
        console.error('카테고리 로딩 실패:', error)
        console.error('에러 상세:', error.response)
        const errorMessage = error.response?.data?.detail || error.message || '알 수 없는 오류가 발생했습니다.'
        alert('카테고리를 불러오는데 실패했습니다: ' + errorMessage)
      } finally {
        this.loadingCategories = false
      }
    },
    async createOntology() {
      this.creating = true
      try {
        const response = await ontologyAPI.create(this.newOntology)
        this.ontologies.push(response.data)
        this.newOntology = { name: '', description: '' }
        this.showCreateForm = false
        alert('온톨로지가 생성되었습니다.')
      } catch (error) {
        console.error('온톨로지 생성 실패:', error)
        alert('온톨로지 생성에 실패했습니다.')
      } finally {
        this.creating = false
      }
    },
    closeCreateForm() {
      this.showCreateForm = false
      this.newOntology = { name: '', description: '' }
    },
    selectOntology(ontology) {
      this.selectedOntology = ontology
      this.loadCategories()
    },
    backToOntologies() {
      this.selectedOntology = null
      this.categories = []
      this.selectedCategory = null
    },
    async editOntology(ontology) {
      this.editingOntology = { ...ontology }
    },
    closeEditOntology() {
      this.editingOntology = null
    },
    async updateOntology() {
      try {
        const response = await ontologyAPI.update(
          this.editingOntology.id,
          {
            name: this.editingOntology.name,
            description: this.editingOntology.description
          }
        )
        const index = this.ontologies.findIndex(o => o.id === this.editingOntology.id)
        if (index !== -1) {
          this.ontologies[index] = response.data
        }
        if (this.selectedOntology && this.selectedOntology.id === this.editingOntology.id) {
          this.selectedOntology = response.data
        }
        this.editingOntology = null
        alert('온톨로지가 수정되었습니다.')
      } catch (error) {
        console.error('온톨로지 수정 실패:', error)
        alert('온톨로지 수정에 실패했습니다.')
      }
    },
    async deleteOntology(id) {
      if (!confirm('정말 이 온톨로지를 삭제하시겠습니까? 관련된 모든 카테고리도 함께 삭제됩니다.')) {
        return
      }
      try {
        await ontologyAPI.delete(id)
        this.ontologies = this.ontologies.filter(o => o.id !== id)
        if (this.selectedOntology && this.selectedOntology.id === id) {
          this.backToOntologies()
        }
        alert('온톨로지가 삭제되었습니다.')
      } catch (error) {
        console.error('온톨로지 삭제 실패:', error)
        alert('온톨로지 삭제에 실패했습니다.')
      }
    },
    async createCategory() {
      if (!this.selectedOntology) {
        alert('온톨로지를 먼저 선택해주세요.')
        this.showCategoryCreateForm = false
        return
      }
      
      if (!this.newCategory.name || !this.newCategory.name.trim()) {
        alert('카테고리명을 입력해주세요.')
        return
      }
      
      // 중복 체크
      const existingCategory = this.categories.find(
        cat => cat.name.toLowerCase().trim() === this.newCategory.name.toLowerCase().trim()
      )
      if (existingCategory) {
        alert('이미 동일한 이름의 카테고리가 존재합니다.')
        return
      }
      
      try {
        const response = await categoryAPI.create({
          ontology_id: this.selectedOntology.id,
          name: this.newCategory.name.trim(),
          description: '',
          examples: []
        })
        
        // 카테고리 목록 다시 로드
        await this.loadCategories()
        
        this.newCategory = { name: '' }
        this.showCategoryCreateForm = false
        alert('카테고리가 생성되었습니다.')
      } catch (error) {
        console.error('카테고리 생성 실패:', error)
        console.error('에러 상세:', error.response)
        const errorMessage = error.response?.data?.detail || error.message || '알 수 없는 오류가 발생했습니다.'
        alert('카테고리 생성에 실패했습니다: ' + errorMessage)
      }
    },
    closeCategoryCreateForm() {
      this.showCategoryCreateForm = false
      this.newCategory = { name: '' }
    },
    viewCategoryDetail(category) {
      this.selectedCategory = {
        ...category,
        examples: [...(category.examples || [])]
      }
      this.newExampleForEdit = ''
    },
    closeCategoryDetail() {
      this.selectedCategory = null
      this.newExampleForEdit = ''
    },
    async generateDescriptionForEdit() {
      if (!this.selectedCategory.name.trim()) return
      this.generatingDescription = true
      try {
        const response = await categoryAPI.generateDescription(
          this.selectedCategory.name,
          this.selectedCategory.description || null
        )
        this.selectedCategory.description = response.data.description
      } catch (error) {
        console.error('설명 생성 실패:', error)
        alert('설명 생성에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.generatingDescription = false
      }
    },
    async generateExamplesForEdit() {
      if (!this.selectedCategory.name.trim()) return
      this.generatingExamples = true
      try {
        const response = await categoryAPI.generateExamples(
          this.selectedCategory.name,
          this.selectedCategory.description || null,
          this.selectedCategory.examples && this.selectedCategory.examples.length > 0 ? this.selectedCategory.examples : null
        )
        this.selectedCategory.examples = [
          ...(this.selectedCategory.examples || []),
          ...response.data.examples
        ]
      } catch (error) {
        console.error('예시 생성 실패:', error)
        alert('예시 생성에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.generatingExamples = false
      }
    },
    addManualExampleForEdit() {
      if (!this.newExampleForEdit.trim()) return
      if (!this.selectedCategory.examples) {
        this.selectedCategory.examples = []
      }
      this.selectedCategory.examples.push(this.newExampleForEdit.trim())
      this.newExampleForEdit = ''
    },
    removeExampleFromEdit(index) {
      this.selectedCategory.examples.splice(index, 1)
    },
    editCategory(category) {
      this.viewCategoryDetail(category)
    },
    async updateCategory() {
      try {
        const response = await categoryAPI.update(
          this.selectedCategory.id,
          {
            name: this.selectedCategory.name,
            description: this.selectedCategory.description,
            examples: this.selectedCategory.examples || []
          }
        )
        const index = this.categories.findIndex(c => c.id === this.selectedCategory.id)
        if (index !== -1) {
          this.categories[index] = {
            ...response.data,
            examples: response.data.examples || []
          }
        }
        this.selectedCategory = null
        this.newExampleForEdit = ''
        alert('카테고리가 수정되었습니다.')
      } catch (error) {
        console.error('카테고리 수정 실패:', error)
        alert('카테고리 수정에 실패했습니다.')
      }
    },
    async deleteCategory(id) {
      if (!confirm('정말 이 카테고리를 삭제하시겠습니까?')) {
        return
      }
      try {
        await categoryAPI.delete(id)
        this.categories = this.categories.filter(c => c.id !== id)
        if (this.selectedCategory && this.selectedCategory.id === id) {
          this.selectedCategory = null
        }
        alert('카테고리가 삭제되었습니다.')
      } catch (error) {
        console.error('카테고리 삭제 실패:', error)
        alert('카테고리 삭제에 실패했습니다.')
      }
    },
    async reviewCategory() {
      if (!this.selectedCategory) return
      
      this.reviewing = true
      try {
        const response = await categoryAPI.review(
          this.selectedCategory.id,
          {
            id: this.selectedCategory.id,
            ontology_id: this.selectedCategory.ontology_id,
            name: this.selectedCategory.name,
            description: this.selectedCategory.description || null,
            examples: this.selectedCategory.examples || []
          }
        )
        this.reviewResult = response.data
      } catch (error) {
        console.error('카테고리 검토 실패:', error)
        alert('카테고리 검토에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.reviewing = false
      }
    },
    closeReviewResult() {
      this.reviewResult = null
    },
    getScoreClass(score) {
      if (score >= 0.8) return 'score-excellent'
      if (score >= 0.6) return 'score-good'
      if (score >= 0.4) return 'score-fair'
      return 'score-poor'
    },
    getSuggestionTypeLabel(type) {
      const labels = {
        'description': '설명',
        'examples': '예시',
        'name': '카테고리명',
        'structure': '구조',
        'consistency': '일관성',
        'completeness': '완성도',
        'duplication': '중복',
        'clarity': '명확성',
        'general': '일반'
      }
      return labels[type] || type
    },
    getPriorityLabel(priority) {
      const labels = {
        'high': '높음',
        'medium': '보통',
        'low': '낮음'
      }
      return labels[priority] || priority
    },
    navigateToCategory(categoryName) {
      // 카테고리 이름으로 카테고리 찾기
      const category = this.categories.find(cat => cat.name === categoryName)
      if (category) {
        // 모달 닫기
        this.closeReviewAllResult()
        // 카테고리 선택 및 상세 보기
        this.$nextTick(() => {
          this.viewCategoryDetail(category)
        })
      } else {
        alert(`카테고리 "${categoryName}"를 찾을 수 없습니다.`)
      }
    },
    async openClassifyTest(ontology) {
      this.classifyTestOntology = ontology
      this.classifyTestText = ''
      this.classifyTestResult = null
      this.showClassifyTestModal = true
      
      // 카테고리 로드
      try {
        const response = await categoryAPI.getByOntology(ontology.id)
        this.classifyTestCategories = response.data.map(cat => ({
          id: cat.id,
          ontology_id: cat.ontology_id,
          name: cat.name,
          description: cat.description || null,
          examples: cat.examples || []
        }))
      } catch (error) {
        console.error('카테고리 로딩 실패:', error)
        this.classifyTestCategories = []
      }
    },
    closeClassifyTestModal() {
      this.showClassifyTestModal = false
      this.classifyTestOntology = null
      this.classifyTestCategories = []
      this.classifyTestText = ''
      this.classifyTestResult = null
    },
    async runClassifyTest() {
      if (!this.classifyTestText.trim() || this.classifyTestCategories.length === 0) {
        return
      }
      
      this.classifyingTest = true
      this.classifyTestResult = null
      
      try {
        const response = await classifyAPI.classify(this.classifyTestText, this.classifyTestCategories)
        this.classifyTestResult = response.data
      } catch (error) {
        console.error('분류 실패:', error)
        let errorMessage = '알 수 없는 오류가 발생했습니다.'
        if (error.response?.data?.detail) {
          errorMessage = typeof error.response.data.detail === 'string' 
            ? error.response.data.detail 
            : JSON.stringify(error.response.data.detail)
        } else if (error.message) {
          errorMessage = typeof error.message === 'string' 
            ? error.message 
            : JSON.stringify(error.message)
        }
        alert('분류 중 오류가 발생했습니다: ' + errorMessage)
      } finally {
        this.classifyingTest = false
      }
    },
    async loadFromDeck() {
      if (!this.selectedOntology) {
        alert('온톨로지를 먼저 선택해주세요.')
        return
      }
      
      // 슬라이드 패널 열기
      this.showDeckDrawer = true
      this.deckLoading = true
      this.selectedDataset = null
      this.selectedCategoryColumn = ''
      this.selectedLabelColumns = []
      this.autoGenerateDescription = true
      this.deckPreviewRows = []
      this.importProgress = ''
      
      try {
        // 데크(데이터) 목록 가져오기
        const response = await dataAPI.getAll()
        this.deckDatasets = response.data.datasets || []
        
        if (this.deckDatasets.length === 0) {
          alert('데크에 업로드된 데이터가 없습니다.')
          this.closeDeckDrawer()
          return
        }
      } catch (error) {
        console.error('데크 목록 불러오기 실패:', error)
        alert('데크 목록을 불러오는데 실패했습니다.')
        this.closeDeckDrawer()
      } finally {
        this.deckLoading = false
      }
    },
    closeDeckDrawer() {
      this.showDeckDrawer = false
      this.selectedDataset = null
      this.selectedCategoryColumn = ''
      this.selectedLabelColumns = []
      this.deckPreviewRows = []
      this.importProgress = ''
    },
    async selectDeckDataset(dataset) {
      this.selectedDataset = dataset
      this.selectedCategoryColumn = ''
      this.selectedLabelColumns = []
      this.deckLoading = true
      
      try {
        // 미리보기용 데이터 가져오기 (처음 10개)
        const rowsResponse = await dataAPI.getRows(dataset.id, 1, 10)
        this.deckPreviewRows = rowsResponse.data.rows || []
        
        // 첫 번째 컬럼을 기본 선택
        if (dataset.columns && dataset.columns.length > 0) {
          this.selectedCategoryColumn = dataset.columns[0]
        }
      } catch (error) {
        console.error('데이터셋 미리보기 실패:', error)
        alert('데이터셋 미리보기를 불러오는데 실패했습니다.')
      } finally {
        this.deckLoading = false
      }
    },
    getPreviewValue(row, column) {
      const value = row.data[column]
      if (value === null || value === undefined || value === '') {
        return '-'
      }
      const str = value.toString()
      return str.length > 30 ? str.substring(0, 30) + '...' : str
    },
    // 배열 랜덤 셔플 유틸리티
    shuffleArray(array) {
      const shuffled = [...array]
      for (let i = shuffled.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]]
      }
      return shuffled
    },
    async importFromDeck() {
      if (!this.selectedDataset || !this.selectedCategoryColumn) {
        alert('데이터셋과 카테고리 컬럼을 선택해주세요.')
        return
      }
      
      this.deckImporting = true
      this.importProgress = '데이터 로딩 중...'
      
      try {
        // 데이터셋의 모든 행 데이터 가져오기
        let allRows = []
        let currentPage = 1
        const pageSize = 100
        
        while (true) {
          const rowsResponse = await dataAPI.getRows(this.selectedDataset.id, currentPage, pageSize)
          const rows = rowsResponse.data.rows || []
          if (rows.length === 0) break
          
          allRows = allRows.concat(rows)
          this.importProgress = `데이터 로딩 중... (${allRows.length}행)`
          
          if (rows.length < pageSize || allRows.length >= rowsResponse.data.total_count) {
            break
          }
          currentPage++
        }
        
        if (allRows.length === 0) {
          alert('데이터셋에 행이 없습니다.')
          return
        }
        
        this.importProgress = '카테고리 분석 중...'
        
        // 선택된 컬럼에서 고유 값 추출
        const categoryMap = new Map() // 카테고리명 -> 예시들 (전체 수집)
        
        allRows.forEach(row => {
          const categoryValue = row.data[this.selectedCategoryColumn]
          if (categoryValue && categoryValue.toString().trim()) {
            const categoryName = categoryValue.toString().trim()
            
            if (!categoryMap.has(categoryName)) {
              categoryMap.set(categoryName, [])
            }
            
            // 다중 컬럼 값을 띄어쓰기로 합쳐서 하나의 예시로 만듦
            if (this.selectedLabelColumns.length > 0) {
              const parts = []
              for (const labelCol of this.selectedLabelColumns) {
                if (row.data[labelCol]) {
                  const value = row.data[labelCol].toString().trim()
                  if (value) {
                    parts.push(value)
                  }
                }
              }
              
              if (parts.length > 0) {
                const combinedExample = parts.join(' ')
                const examples = categoryMap.get(categoryName)
                // 중복 체크 후 추가 (전체 수집)
                if (!examples.includes(combinedExample)) {
                  examples.push(combinedExample)
                }
              }
            }
          }
        })
        
        if (categoryMap.size === 0) {
          alert('카테고리로 사용할 수 있는 값이 없습니다.')
          return
        }
        
        // 카테고리 생성
        let createdCount = 0
        let skippedCount = 0
        const totalCategories = categoryMap.size
        let processedCount = 0
        const createdCategories = [] // AI 설명 생성용
        
        for (const [categoryName, allExamples] of categoryMap) {
          processedCount++
          this.importProgress = `카테고리 생성 중... (${processedCount}/${totalCategories})`
          
          // 예시를 랜덤으로 섞어서 5개만 선택
          const shuffledExamples = this.shuffleArray(allExamples)
          const selectedExamples = shuffledExamples.slice(0, 5)
          
          try {
            const response = await categoryAPI.create({
              ontology_id: this.selectedOntology.id,
              name: categoryName,
              description: '',
              examples: selectedExamples
            })
            createdCount++
            createdCategories.push({
              id: response.data.id,
              name: categoryName,
              examples: selectedExamples
            })
          } catch (error) {
            if (error.response?.status === 400) {
              skippedCount++
            } else {
              console.error(`카테고리 "${categoryName}" 생성 실패:`, error)
            }
          }
        }
        
        // AI 설명 자동 생성 (비동기 병렬 처리)
        if (this.autoGenerateDescription && createdCategories.length > 0) {
          this.importProgress = 'AI 설명 생성 중...'
          
          // 3개씩 배치로 병렬 처리
          const batchSize = 3
          let completedCount = 0
          
          for (let i = 0; i < createdCategories.length; i += batchSize) {
            const batch = createdCategories.slice(i, i + batchSize)
            
            // 배치 내에서 병렬 실행
            const promises = batch.map(async (cat) => {
              try {
                const descResponse = await categoryAPI.generateDescription(cat.name, null)
                if (descResponse.data.description) {
                  await categoryAPI.update(cat.id, {
                    name: cat.name,
                    description: descResponse.data.description,
                    examples: cat.examples
                  })
                }
              } catch (error) {
                console.error(`카테고리 "${cat.name}" 설명 생성 실패:`, error)
              }
            })
            
            await Promise.all(promises)
            completedCount += batch.length
            this.importProgress = `AI 설명 생성 중... (${completedCount}/${createdCategories.length})`
          }
        }
        
        // 카테고리 목록 다시 로드
        await this.loadCategories()
        
        let message = `${createdCount}개의 카테고리가 생성되었습니다.`
        if (this.selectedLabelColumns.length > 0) {
          message += `\n각 카테고리에 예시 데이터가 추가되었습니다.`
        }
        if (this.autoGenerateDescription) {
          message += `\nAI가 각 카테고리의 설명을 생성했습니다.`
        }
        if (skippedCount > 0) {
          message += `\n${skippedCount}개의 중복된 카테고리는 건너뛰었습니다.`
        }
        alert(message)
        
        this.closeDeckDrawer()
      } catch (error) {
        console.error('데크에서 불러오기 실패:', error)
        alert('데크에서 불러오는데 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.deckImporting = false
        this.importProgress = ''
      }
    },
    async reviewAllCategories() {
      if (!this.selectedOntology || this.categories.length === 0) return
      
      this.reviewingAll = true
      try {
        const response = await categoryAPI.reviewAll(
          this.selectedOntology.id,
          this.categories
        )
        this.reviewAllResult = response.data
      } catch (error) {
        console.error('전체 카테고리 검토 실패:', error)
        alert('전체 카테고리 검토에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.reviewingAll = false
      }
    },
    closeReviewAllResult() {
      this.reviewAllResult = null
    }
  }
}
</script>

<style scoped>
.ontology-management {
  padding: 2rem 0;
  min-height: calc(100vh - 200px);
}

/* 온톨로지 생성 전체 화면 */
.create-ontology-screen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem;
  overflow-y: auto;
}

.create-container {
  background: white;
  border-radius: 20px;
  padding: 3rem;
  width: 100%;
  max-width: 800px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  animation: slideUp 0.3s ease-out;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.create-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  padding-bottom: 1.5rem;
  border-bottom: 2px solid #f0f0f0;
}

.create-header h2 {
  margin: 0;
  font-size: 2rem;
  color: #333;
}

.btn-close-large {
  background: none;
  border: none;
  font-size: 2.5rem;
  cursor: pointer;
  color: #999;
  line-height: 1;
  padding: 0;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: all 0.2s;
}

.btn-close-large:hover {
  background: #f0f0f0;
  color: #333;
}

.create-form {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.large-input,
.large-textarea {
  padding: 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 1.1rem;
  font-family: inherit;
  transition: all 0.3s;
}

.large-input:focus,
.large-textarea:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.btn-large {
  padding: 1rem 2rem;
  font-size: 1.1rem;
}

/* 온톨로지 목록 화면 */
.ontologies-list-view {
  width: 100%;
}

/* 카테고리 관리 화면 */
.categories-management-view {
  width: 100%;
}

.view-header {
  margin-bottom: 2rem;
  padding-bottom: 1.5rem;
  border-bottom: 2px solid #e0e0e0;
}

.back-button {
  background: none;
  border: none;
  color: #667eea;
  font-size: 1rem;
  cursor: pointer;
  padding: 0.5rem 0;
  margin-bottom: 1rem;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.back-button:hover {
  color: #764ba2;
  transform: translateX(-4px);
}

.ontology-info h2 {
  margin: 0 0 0.5rem 0;
  font-size: 2rem;
  color: #333;
}

.ontology-info p {
  margin: 0;
  color: #666;
  font-size: 1.1rem;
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

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid #f0f0f0;
}

.header-title-section {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.header-title-section h3 {
  margin: 0;
  font-size: 1.5rem;
  color: #333;
}

.count-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32px;
  height: 32px;
  padding: 0 0.75rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 16px;
  font-size: 0.9rem;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.btn-create {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.75rem 1.5rem;
}

.btn-icon {
  font-size: 1rem;
}

.loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 4rem 2rem;
  color: #666;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 1rem;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.empty-state {
  text-align: center;
  padding: 4rem 2rem;
  color: #999;
}

.empty-icon {
  font-size: 4rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.empty-state h4 {
  margin: 0 0 0.5rem 0;
  color: #666;
  font-size: 1.2rem;
}

.empty-state p {
  margin: 0;
  color: #999;
  font-size: 0.95rem;
}

/* 팬시한 그리드 디자인 */
.ontologies-grid,
.categories-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1.5rem;
  padding: 0.5rem 0;
}

.ontology-card,
.category-card {
  position: relative;
  background: white;
  border-radius: 16px;
  padding: 0;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid #e8e8e8;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.ontology-card::before,
.category-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
  opacity: 0;
  transition: opacity 0.3s;
}

.ontology-card:hover,
.category-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
  border-color: #667eea;
}

.ontology-card:hover::before,
.category-card:hover::before {
  opacity: 1;
}

.card-glow {
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(102, 126, 234, 0.1) 0%, transparent 70%);
  opacity: 0;
  transition: opacity 0.3s;
  pointer-events: none;
}

.ontology-card:hover .card-glow,
.category-card:hover .card-glow {
  opacity: 1;
}

.card-content {
  padding: 1.5rem;
  position: relative;
  z-index: 1;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
  gap: 1rem;
}

.ontology-name,
.category-name {
  font-size: 1.15rem;
  font-weight: 600;
  color: #2d3748;
  line-height: 1.4;
  margin: 0;
  flex: 1;
  word-break: break-word;
}

.ontology-badge,
.category-badge {
  display: flex;
  gap: 0.5rem;
  flex-shrink: 0;
}

.badge-item {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.25rem 0.5rem;
  background: #f0f4ff;
  color: #667eea;
  border-radius: 8px;
  font-size: 0.75rem;
  font-weight: 500;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #f0f0f0;
}

.ontology-meta,
.category-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  flex: 1;
}

.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.8rem;
  color: #718096;
}

.meta-icon {
  font-size: 0.9rem;
}

.card-actions {
  display: flex;
  gap: 0.5rem;
}

.action-btn {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 8px;
  background: #f7fafc;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  font-size: 1rem;
}

.action-btn:hover {
  transform: scale(1.1);
}

.edit-btn:hover {
  background: #e6f3ff;
}

.delete-btn:hover {
  background: #ffe6e6;
}

.test-btn:hover {
  background: #e6f0ff;
}

.category-form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-group label {
  font-weight: 500;
  color: #555;
}

.input-with-button {
  display: flex;
  gap: 0.5rem;
  align-items: flex-start;
}

.input-with-button textarea {
  flex: 1;
}

.form-group input,
.form-group textarea {
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 5px;
  font-size: 1rem;
  font-family: inherit;
}

.form-group input:focus,
.form-group textarea:focus {
  outline: none;
  border-color: #667eea;
}

/* 예시 관리 섹션 */
.examples-section {
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 5px;
  border-left: 4px solid #667eea;
}

.examples-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.examples-header label {
  font-weight: 500;
  color: #555;
  margin: 0;
}

.examples-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.example-item-editable {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.example-input {
  flex: 1;
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 5px;
  font-size: 0.9rem;
}

.example-input:focus {
  outline: none;
  border-color: #667eea;
}

.add-example-form {
  display: flex;
  gap: 0.5rem;
}

.btn-remove {
  background: #dc3545;
  color: white;
  border: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  transition: all 0.2s;
  flex-shrink: 0;
}

.btn-remove:hover {
  background: #c82333;
  transform: scale(1.1);
}

.form-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: flex-end;
  margin-top: 0.5rem;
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

.btn-ai {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  white-space: nowrap;
}

.btn-ai:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(245, 87, 108, 0.4);
}

.btn-small {
  padding: 0.5rem 1rem;
  font-size: 0.9rem;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0,0,0,0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 10px;
  padding: 2rem;
  width: 90%;
  max-width: 600px;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 10px 40px rgba(0,0,0,0.2);
}

.modal.large-modal {
  max-width: 800px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.modal-header h3 {
  margin: 0;
}

.header-actions-group {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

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

.btn-close {
  background: none;
  border: none;
  font-size: 2rem;
  cursor: pointer;
  color: #999;
  line-height: 1;
  padding: 0;
  width: 30px;
  height: 30px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: all 0.2s;
}

.btn-close:hover {
  background: #f0f0f0;
  color: #333;
}

.modal h3 {
  margin-bottom: 1.5rem;
  color: #333;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
  margin-top: 1rem;
}

/* 검토 결과 모달 스타일 */
.review-modal {
  max-width: 700px;
}

.review-content {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.score-section {
  text-align: center;
  padding: 2rem;
  background: #f8f9fa;
  border-radius: 10px;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1rem;
  font-weight: bold;
  border: 6px solid;
}

.score-circle.score-excellent {
  background: #d4edda;
  border-color: #28a745;
  color: #155724;
}

.score-circle.score-good {
  background: #d1ecf1;
  border-color: #17a2b8;
  color: #0c5460;
}

.score-circle.score-fair {
  background: #fff3cd;
  border-color: #ffc107;
  color: #856404;
}

.score-circle.score-poor {
  background: #f8d7da;
  border-color: #dc3545;
  color: #721c24;
}

.score-value {
  font-size: 2.5rem;
  line-height: 1;
}

.score-label {
  font-size: 0.9rem;
  margin-top: 0.25rem;
}

.score-summary {
  margin-top: 1rem;
  color: #666;
  font-size: 1rem;
}

.suggestions-section h4 {
  margin-bottom: 1rem;
  color: #333;
  font-size: 1.2rem;
}

.category-scores-section {
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 10px;
  margin-bottom: 1rem;
}

.category-scores-section h4 {
  margin-bottom: 1rem;
  color: #333;
  font-size: 1.2rem;
}

.category-scores-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.category-score-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem;
  background: white;
  border-radius: 8px;
  border-left: 4px solid #667eea;
  transition: all 0.2s ease;
}

.category-score-item.clickable {
  cursor: pointer;
}

.category-score-item.clickable:hover {
  background: #f0f4ff;
  transform: translateX(4px);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.15);
  border-left-color: #667eea;
}

.category-score-name {
  font-weight: 500;
  color: #333;
}

.category-score-item.clickable:hover .category-score-name {
  color: #667eea;
}

.category-score-value {
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-weight: 600;
  font-size: 0.9rem;
}

.category-score-value.score-excellent {
  background: #d4edda;
  color: #155724;
}

.category-score-value.score-good {
  background: #d1ecf1;
  color: #0c5460;
}

.category-score-value.score-fair {
  background: #fff3cd;
  color: #856404;
}

.category-score-value.score-poor {
  background: #f8d7da;
  color: #721c24;
}

.no-suggestions {
  text-align: center;
  padding: 2rem;
  color: #28a745;
  background: #d4edda;
  border-radius: 5px;
}

.suggestions-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.suggestion-item {
  padding: 1rem;
  border-radius: 8px;
  border-left: 4px solid;
  background: #f8f9fa;
}

.suggestion-item.priority-high {
  border-left-color: #dc3545;
  background: #fff5f5;
}

.suggestion-item.priority-medium {
  border-left-color: #ffc107;
  background: #fffbf0;
}

.suggestion-item.priority-low {
  border-left-color: #17a2b8;
  background: #f0f9fa;
}

.suggestion-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.suggestion-type {
  font-weight: 600;
  color: #333;
  font-size: 0.9rem;
}

.suggestion-priority {
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.8rem;
  font-weight: 500;
}

.suggestion-priority.priority-high {
  background: #dc3545;
  color: white;
}

.suggestion-priority.priority-medium {
  background: #ffc107;
  color: #856404;
}

.suggestion-priority.priority-low {
  background: #17a2b8;
  color: white;
}

.suggestion-message {
  margin: 0.5rem 0;
  color: #555;
  line-height: 1.6;
}

.suggestion-recommendation {
  margin: 0.5rem 0 0 0;
  padding: 0.75rem;
  background: white;
  border-radius: 5px;
  color: #333;
  font-size: 0.9rem;
  border-left: 3px solid #667eea;
}

/* 데크 불러오기 슬라이드 패널 */
.drawer-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 2000;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.drawer-panel {
  position: fixed;
  top: 0;
  right: 0;
  width: 550px;
  max-width: 90vw;
  height: 100vh;
  background: white;
  box-shadow: -4px 0 20px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  animation: slideIn 0.3s ease-out;
}

@keyframes slideIn {
  from { transform: translateX(100%); }
  to { transform: translateX(0); }
}

.drawer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.5rem;
  border-bottom: 1px solid #e0e0e0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.drawer-header h3 {
  margin: 0;
  font-size: 1.3rem;
  font-weight: 600;
}

.drawer-header .btn-close {
  color: white;
  font-size: 1.8rem;
}

.drawer-header .btn-close:hover {
  background: rgba(255, 255, 255, 0.2);
}

.drawer-content {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.drawer-section {
  margin-bottom: 2rem;
}

.section-label {
  display: block;
  font-weight: 600;
  color: #333;
  margin-bottom: 1rem;
  font-size: 1rem;
}

.loading-inline {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  color: #666;
}

.loading-spinner-small {
  width: 20px;
  height: 20px;
  border: 2px solid #f3f3f3;
  border-top: 2px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.dataset-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.dataset-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.dataset-item:hover {
  border-color: #667eea;
  background: #f8f9ff;
}

.dataset-item.selected {
  border-color: #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
}

.dataset-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.dataset-name {
  font-weight: 600;
  color: #333;
}

.dataset-meta {
  font-size: 0.85rem;
  color: #666;
}

.check-mark {
  color: #667eea;
  font-size: 1.5rem;
  font-weight: bold;
}

.column-mapping {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.mapping-row {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.mapping-row label {
  font-weight: 500;
  color: #444;
  font-size: 0.95rem;
}

.column-select {
  padding: 0.75rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  background: white;
  cursor: pointer;
  transition: all 0.2s;
}

.column-select:focus {
  outline: none;
  border-color: #667eea;
}

.mapping-hint {
  font-size: 0.8rem;
  color: #888;
  margin: 0;
}

.preview-table-container {
  overflow-x: auto;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
}

.preview-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.preview-table th,
.preview-table td {
  padding: 0.6rem 0.8rem;
  text-align: left;
  border-bottom: 1px solid #e0e0e0;
  white-space: nowrap;
}

.preview-table th {
  background: #f8f9fa;
  font-weight: 600;
  color: #333;
  position: relative;
}

.preview-table tbody tr:hover {
  background: #f8f9ff;
}

.preview-table .highlight-category {
  background: rgba(102, 126, 234, 0.15);
}

.preview-table .highlight-label {
  background: rgba(240, 147, 251, 0.15);
}

.column-badge {
  display: inline-block;
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  font-size: 0.65rem;
  font-weight: 600;
  margin-left: 0.5rem;
  vertical-align: middle;
}

.column-badge.category {
  background: #667eea;
  color: white;
}

.column-badge.label {
  background: #f093fb;
  color: white;
}

.preview-note {
  font-size: 0.8rem;
  color: #888;
  margin-top: 0.5rem;
  text-align: right;
}

.drawer-footer {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.5rem;
  border-top: 1px solid #e0e0e0;
  background: #f8f9fa;
}

.footer-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
}

.import-progress {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.75rem;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border-radius: 8px;
  color: #667eea;
  font-weight: 500;
  font-size: 0.9rem;
}

/* 분류 테스트 모달 */
.classify-test-modal {
  max-width: 600px;
}

.classify-textarea {
  width: 100%;
  padding: 1rem;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 1rem;
  resize: vertical;
  font-family: inherit;
}

.classify-textarea:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.category-tags-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
  max-height: 150px;
  overflow-y: auto;
}

.category-tag-preview {
  display: inline-block;
  padding: 0.4rem 0.8rem;
  background: white;
  border: 1px solid #ddd;
  border-radius: 20px;
  font-size: 0.85rem;
  color: #666;
  transition: all 0.2s;
}

.category-tag-preview.active {
  background: #667eea;
  color: white;
  border-color: #667eea;
  font-weight: 600;
}

.classify-result-box {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 10px;
  border-left: 4px solid #667eea;
}

.classify-result-box h4 {
  margin: 0 0 1rem 0;
  color: #333;
  font-size: 1.1rem;
}

.result-content {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.result-category,
.result-confidence {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.result-label {
  font-weight: 600;
  color: #666;
  min-width: 80px;
}

.result-value {
  font-weight: 600;
  font-size: 1.1rem;
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
  background: white;
}

.result-value.score-excellent {
  color: #27ae60;
  background: #d4edda;
}

.result-value.score-good {
  color: #0c5460;
  background: #d1ecf1;
}

.result-value.score-fair {
  color: #856404;
  background: #fff3cd;
}

.result-value.score-poor {
  color: #721c24;
  background: #f8d7da;
}

.result-reasoning {
  margin-top: 0.5rem;
}

.result-reasoning .result-label {
  display: block;
  margin-bottom: 0.5rem;
}

.result-text {
  margin: 0;
  padding: 0.75rem;
  background: white;
  border-radius: 6px;
  color: #555;
  line-height: 1.6;
}

.warning-box {
  padding: 1rem;
  background: #fff3cd;
  border: 1px solid #ffc107;
  border-radius: 8px;
  color: #856404;
  margin-bottom: 1rem;
}

.btn-full {
  width: 100%;
  margin-top: 1rem;
}

/* 체크박스 컬럼 리스트 */
.checkbox-column-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e0e0e0;
}

.checkbox-item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem 0.75rem;
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.9rem;
}

.checkbox-item:hover:not(.disabled) {
  border-color: #667eea;
  background: #f8f9ff;
}

.checkbox-item.disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.checkbox-item input[type="checkbox"] {
  width: 16px;
  height: 16px;
  cursor: pointer;
}

.checkbox-item input[type="checkbox"]:checked + span {
  color: #667eea;
  font-weight: 500;
}

.disabled-hint {
  font-size: 0.75rem;
  color: #888;
}

/* AI 옵션 스타일 */
.ai-option {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px dashed #e0e0e0;
}

.checkbox-label-main {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 1rem;
  background: linear-gradient(135deg, rgba(240, 147, 251, 0.1) 0%, rgba(245, 87, 108, 0.1) 100%);
  border: 2px solid rgba(240, 147, 251, 0.3);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.checkbox-label-main:hover {
  border-color: #f093fb;
  background: linear-gradient(135deg, rgba(240, 147, 251, 0.15) 0%, rgba(245, 87, 108, 0.15) 100%);
}

.checkbox-label-main input[type="checkbox"] {
  width: 20px;
  height: 20px;
  margin-top: 2px;
  cursor: pointer;
}

.checkbox-text {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.checkbox-text strong {
  color: #333;
  font-size: 1rem;
}

.checkbox-text small {
  color: #666;
  font-size: 0.85rem;
}

/* 체크박스 라벨 스타일 (필요한 경우) */
.checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  cursor: pointer;
}

.form-hint {
  font-size: 0.85rem;
  color: #666;
  margin-top: 0.5rem;
  line-height: 1.4;
}
</style>
