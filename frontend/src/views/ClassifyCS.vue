<template>
  <div class="classify-cs">
    <div class="page-header">
      <h2>데이터 분류</h2>
      <p>데이터를 입력하면 정의된 온톨로지로 자동 분류됩니다</p>
    </div>

    <div class="content-container">
      <!-- 분류 입력 폼 -->
      <div class="card classify-card">
        <h3>데이터 입력</h3>
        <div v-if="categories.length === 0" class="warning-box">
          <p>⚠️ 먼저 온톨로지를 정의해주세요. <router-link to="/">온톨로지 관리 페이지</router-link>로 이동하세요.</p>
        </div>
        <form @submit.prevent="classifyText" class="classify-form">
          <div class="form-group">
            <label for="cs-text">분류할 데이터 *</label>
            <textarea
              id="cs-text"
              v-model="csText"
              placeholder="분류할 데이터 내용을 입력하세요..."
              rows="8"
              required
              :disabled="categories.length === 0 || classifying"
            ></textarea>
          </div>
          <button 
            type="submit" 
            class="btn btn-primary"
            :disabled="categories.length === 0 || classifying || !csText.trim()"
          >
            {{ classifying ? '분류 중...' : '분류하기' }}
          </button>
        </form>
      </div>

      <!-- 분류 결과 -->
      <div v-if="classificationResult" class="card result-card">
        <h3>분류 결과</h3>
        <div class="result-content">
          <div class="result-category">
            <span class="result-label">분류된 카테고리:</span>
            <span class="result-value">{{ classificationResult.category }}</span>
          </div>
          <div v-if="classificationResult.confidence_score !== null && classificationResult.confidence_score !== undefined" class="result-confidence">
            <span class="result-label">정확도 점수:</span>
            <span class="result-value score-value" :class="getScoreClass(classificationResult.confidence_score)">
              {{ classificationResult.confidence_score }}점
            </span>
          </div>
          <div v-else-if="classificationResult.confidence" class="result-confidence">
            <span class="result-label">신뢰도:</span>
            <span class="result-value">{{ (classificationResult.confidence * 100).toFixed(1) }}%</span>
          </div>
          <div v-if="classificationResult.reasoning" class="result-reasoning">
            <span class="result-label">분류 이유:</span>
            <p class="reasoning-text">{{ classificationResult.reasoning }}</p>
          </div>
        </div>
      </div>

      <!-- 등록된 카테고리 목록 -->
      <div class="card categories-preview-card">
        <h3>사용 가능한 카테고리</h3>
        <div v-if="loading" class="loading">로딩 중...</div>
        <div v-else-if="categories.length === 0" class="empty-state">
          <p>등록된 카테고리가 없습니다.</p>
        </div>
        <div v-else class="categories-preview">
          <div 
            v-for="category in categories" 
            :key="category.id" 
            class="category-badge"
            :class="{ 'active': classificationResult && classificationResult.category === category.name }"
          >
            {{ category.name }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { categoryAPI, classifyAPI } from '../services/api'

export default {
  name: 'ClassifyCS',
  data() {
    return {
      csText: '',
      categories: [],
      loading: false,
      classifying: false,
      classificationResult: null
    }
  },
  mounted() {
    this.loadCategories()
  },
  methods: {
    async loadCategories() {
      this.loading = true
      try {
        const response = await categoryAPI.getAll()
        this.categories = response.data
      } catch (error) {
        console.error('카테고리 로딩 실패:', error)
        alert('카테고리를 불러오는데 실패했습니다.')
      } finally {
        this.loading = false
      }
    },
    async classifyText() {
      if (!this.csText.trim() || this.categories.length === 0) {
        return
      }

      this.classifying = true
      this.classificationResult = null

      try {
        const response = await classifyAPI.classify(this.csText, this.categories)
        this.classificationResult = response.data
      } catch (error) {
        console.error('분류 실패:', error)
        alert('분류 중 오류가 발생했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.classifying = false
      }
    },
    getScoreClass(score) {
      if (score >= 80) return 'score-excellent'
      if (score >= 60) return 'score-good'
      if (score >= 40) return 'score-fair'
      return 'score-poor'
    }
  }
}
</script>

<style scoped>
.classify-cs {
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

.warning-box {
  background: #fff3cd;
  border: 1px solid #ffc107;
  border-radius: 5px;
  padding: 1rem;
  margin-bottom: 1.5rem;
  color: #856404;
}

.warning-box a {
  color: #667eea;
  text-decoration: none;
  font-weight: 500;
}

.warning-box a:hover {
  text-decoration: underline;
}

.classify-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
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

.form-group textarea {
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 5px;
  font-size: 1rem;
  font-family: inherit;
  resize: vertical;
}

.form-group textarea:focus {
  outline: none;
  border-color: #667eea;
}

.form-group textarea:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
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

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.result-card {
  border: 2px solid #667eea;
}

.result-content {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.result-category,
.result-confidence {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.result-label {
  font-weight: 600;
  color: #555;
  min-width: 120px;
}

.result-value {
  font-size: 1.2rem;
  font-weight: 600;
  color: #667eea;
  padding: 0.5rem 1rem;
  background: #f0f4ff;
  border-radius: 5px;
}

.score-value.score-excellent {
  background: #d4edda;
  color: #155724;
}

.score-value.score-good {
  background: #d1ecf1;
  color: #0c5460;
}

.score-value.score-fair {
  background: #fff3cd;
  color: #856404;
}

.score-value.score-poor {
  background: #f8d7da;
  color: #721c24;
}

.result-reasoning {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.reasoning-text {
  color: #666;
  line-height: 1.6;
  padding: 1rem;
  background: #f9f9f9;
  border-radius: 5px;
  border-left: 4px solid #667eea;
}

.categories-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.category-badge {
  padding: 0.5rem 1rem;
  background: #e9ecef;
  border-radius: 20px;
  font-size: 0.9rem;
  color: #555;
  transition: all 0.3s;
}

.category-badge.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  transform: scale(1.05);
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.loading {
  text-align: center;
  padding: 2rem;
  color: #666;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #999;
}
</style>
