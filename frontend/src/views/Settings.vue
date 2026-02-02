<template>
  <div class="settings">
    <div class="page-header">
      <h2>환경 설정</h2>
      <p>LLM 모델 및 API 키를 설정하세요</p>
    </div>

    <div class="content-container">
      <div class="card settings-card">
        <h3>LLM 모델 설정</h3>
        <form @submit.prevent="saveSettings" class="settings-form">
          <div class="form-group">
            <label for="model-type">모델 타입 *</label>
            <select
              id="model-type"
              v-model="config.model_type"
              @change="onModelTypeChange"
              class="form-select"
              required
            >
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
            </select>
          </div>

          <!-- Gemini 설정 -->
          <div v-if="config.model_type === 'gemini'" class="model-settings">
            <div class="form-group">
              <label for="google-api-key">Google API 키 *</label>
              <input
                id="google-api-key"
                v-model="config.google_api_key"
                type="password"
                placeholder=".env 파일의 키가 기본값으로 사용됩니다 (비워두면 .env 키 사용)"
              />
              <small class="form-hint">
                Google AI Studio (https://makersuite.google.com/app/apikey)에서 발급받을 수 있습니다.
                비워두면 .env 파일의 GOOGLE_API_KEY가 사용됩니다.
              </small>
            </div>
            <div class="form-group">
              <label for="gemini-model">Gemini 모델</label>
              <div class="model-select-wrapper">
                <select 
                  id="gemini-model" 
                  v-model="config.gemini_model" 
                  class="form-select"
                  :disabled="loadingModels"
                >
                  <option v-if="loadingModels" value="">모델 목록 로딩 중...</option>
                  <option v-else-if="availableModels.length === 0" value="gemini-2.5-flash-lite">기본값 사용</option>
                  <option v-for="model in availableModels" :key="model.name" :value="model.name">
                    {{ model.name }} {{ model.description ? `- ${model.description}` : '' }}
                  </option>
                </select>
                <button
                  type="button"
                  @click="loadAvailableModels"
                  class="btn btn-small btn-refresh"
                  :disabled="loadingModels || config.model_type !== 'gemini'"
                  title="모델 목록 새로고침"
                >
                  {{ loadingModels ? '로딩...' : '🔄' }}
                </button>
              </div>
              <small class="form-hint">
                사용 가능한 모델 목록을 불러와 선택할 수 있습니다.
              </small>
            </div>
          </div>

          <!-- OpenAI 설정 -->
          <div v-if="config.model_type === 'openai'" class="model-settings">
            <div class="form-group">
              <label for="openai-api-key">OpenAI API 키 *</label>
              <input
                id="openai-api-key"
                v-model="config.openai_api_key"
                type="password"
                placeholder="OpenAI API 키를 입력하세요"
              />
              <small class="form-hint">
                OpenAI (https://platform.openai.com/api-keys)에서 발급받을 수 있습니다.
              </small>
            </div>
            <div class="form-group">
              <label for="openai-model">OpenAI 모델</label>
              <select id="openai-model" v-model="config.openai_model" class="form-select">
                <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                <option value="gpt-4">GPT-4</option>
                <option value="gpt-4-turbo-preview">GPT-4 Turbo Preview</option>
              </select>
            </div>
          </div>

          <div class="form-actions">
            <button
              type="button"
              @click="testConnection"
              class="btn btn-secondary"
              :disabled="testing"
            >
              {{ testing ? '테스트 중...' : '연결 테스트' }}
            </button>
            <button type="submit" class="btn btn-primary" :disabled="saving">
              {{ saving ? '저장 중...' : '설정 저장' }}
            </button>
          </div>
        </form>

        <div v-if="testResult" class="test-result" :class="{ 'success': testResult.success, 'error': !testResult.success }">
          <strong>{{ testResult.success ? '✓' : '✗' }}</strong>
          {{ testResult.message }}
        </div>
      </div>

      <div class="card info-card">
        <h3>설정 정보</h3>
        <ul class="info-list">
          <li>
            <strong>현재 모델:</strong>
            <span>{{ config.model_type === 'gemini' ? 'Google Gemini' : 'OpenAI' }}</span>
          </li>
          <li>
            <strong>모델명:</strong>
            <span>{{ config.model_type === 'gemini' ? config.gemini_model : config.openai_model }}</span>
          </li>
          <li>
            <strong>설정 저장 위치:</strong>
            <span>.env 파일 또는 환경 변수</span>
          </li>
        </ul>
        <div class="info-note">
          <p><strong>참고:</strong> 설정은 현재 세션에만 적용됩니다. 영구적으로 저장하려면 .env 파일을 수정하거나 환경 변수를 설정하세요.</p>
        </div>
      </div>

      <!-- API 사용량 모니터링 -->
      <div class="card usage-card">
        <div class="card-header-row">
          <h3>📊 API 사용량 모니터링</h3>
          <div class="header-actions">
            <button @click="loadUsageStats" class="btn btn-small btn-secondary" :disabled="loadingUsage">
              {{ loadingUsage ? '로딩...' : '🔄 새로고침' }}
            </button>
          </div>
        </div>
        
        <div v-if="loadingUsage" class="loading-section">
          <div class="loading-spinner"></div>
          <p>사용량 로딩 중...</p>
        </div>
        
        <div v-else-if="usageStats" class="usage-content">
          <!-- 요약 통계 -->
          <div class="usage-summary">
            <div class="stat-card">
              <div class="stat-value">{{ usageStats.total_calls }}</div>
              <div class="stat-label">총 API 호출</div>
            </div>
            <div class="stat-card success">
              <div class="stat-value">{{ usageStats.successful_calls }}</div>
              <div class="stat-label">성공</div>
            </div>
            <div class="stat-card error">
              <div class="stat-value">{{ usageStats.failed_calls }}</div>
              <div class="stat-label">실패</div>
            </div>
            <div class="stat-card cost">
              <div class="stat-value">${{ usageStats.total_estimated_cost.toFixed(4) }}</div>
              <div class="stat-label">예상 비용</div>
            </div>
          </div>

          <!-- 토큰 사용량 -->
          <div class="token-usage">
            <h4>토큰 사용량</h4>
            <div class="token-bars">
              <div class="token-bar">
                <span class="token-label">입력</span>
                <div class="bar-container">
                  <div class="bar input" :style="{ width: getTokenBarWidth('input') }"></div>
                </div>
                <span class="token-count">{{ formatNumber(usageStats.total_input_tokens) }}</span>
              </div>
              <div class="token-bar">
                <span class="token-label">출력</span>
                <div class="bar-container">
                  <div class="bar output" :style="{ width: getTokenBarWidth('output') }"></div>
                </div>
                <span class="token-count">{{ formatNumber(usageStats.total_output_tokens) }}</span>
              </div>
            </div>
          </div>

          <!-- 작업별 통계 -->
          <div v-if="Object.keys(usageStats.by_operation || {}).length > 0" class="operation-stats">
            <h4>작업별 통계</h4>
            <div class="operation-list">
              <div v-for="(data, op) in usageStats.by_operation" :key="op" class="operation-item">
                <span class="op-name">{{ getOperationLabel(op) }}</span>
                <span class="op-count">{{ data.count }}회</span>
                <span class="op-cost">${{ data.cost.toFixed(4) }}</span>
              </div>
            </div>
          </div>

          <!-- 일별 사용량 그래프 -->
          <div v-if="usageStats.daily_usage && usageStats.daily_usage.length > 0" class="daily-chart">
            <h4>최근 7일 사용량</h4>
            <div class="chart-container">
              <div v-for="day in usageStats.daily_usage" :key="day.date" class="chart-bar-wrapper">
                <div class="chart-bar" :style="{ height: getDailyBarHeight(day.count) }">
                  <span class="bar-tooltip">{{ day.count }}회</span>
                </div>
                <span class="chart-label">{{ formatDate(day.date) }}</span>
              </div>
            </div>
          </div>

          <!-- 최근 로그 -->
          <div v-if="recentLogs && recentLogs.length > 0" class="recent-logs">
            <h4>최근 API 호출</h4>
            <div class="logs-table-container">
              <table class="logs-table">
                <thead>
                  <tr>
                    <th>시간</th>
                    <th>작업</th>
                    <th>모델</th>
                    <th>토큰</th>
                    <th>비용</th>
                    <th>상태</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="log in recentLogs.slice(0, 10)" :key="log.id">
                    <td>{{ formatTime(log.created_at) }}</td>
                    <td>{{ getOperationLabel(log.operation) }}</td>
                    <td>{{ log.model_name }}</td>
                    <td>{{ log.input_tokens + log.output_tokens }}</td>
                    <td>${{ log.estimated_cost.toFixed(6) }}</td>
                    <td>
                      <span :class="['status-badge', log.success ? 'success' : 'error']">
                        {{ log.success ? '성공' : '실패' }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- 로그 초기화 -->
          <div class="usage-actions">
            <button @click="clearUsageLogs" class="btn btn-small btn-danger" :disabled="clearingLogs">
              {{ clearingLogs ? '초기화 중...' : '🗑️ 로그 초기화' }}
            </button>
          </div>
        </div>
        
        <div v-else class="no-usage">
          <p>사용량 데이터가 없습니다. API를 사용하면 여기에 통계가 표시됩니다.</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { configAPI, usageAPI } from '../services/api'

export default {
  name: 'Settings',
  data() {
    return {
      config: {
        model_type: 'gemini',
        google_api_key: '',
        openai_api_key: '',
        openai_model: 'gpt-3.5-turbo',
        gemini_model: 'gemini-2.5-flash-lite'
      },
      availableModels: [],
      loading: false,
      loadingModels: false,
      saving: false,
      testing: false,
      testResult: null,
      // 사용량 모니터링
      loadingUsage: false,
      usageStats: null,
      recentLogs: [],
      clearingLogs: false
    }
  },
  mounted() {
    this.loadSettings()
    this.loadUsageStats()
    // Gemini가 선택되어 있으면 모델 목록 로드
    if (this.config.model_type === 'gemini') {
      this.loadAvailableModels()
    }
  },
  methods: {
    async loadSettings() {
      this.loading = true
      try {
        const response = await configAPI.get()
        this.config = {
          model_type: response.data.model_type,
          google_api_key: response.data.google_api_key || '',
          openai_api_key: response.data.openai_api_key || '',
          openai_model: response.data.openai_model || 'gpt-3.5-turbo',
          gemini_model: response.data.gemini_model || 'gemini-2.5-flash-lite'
        }
        // .env 파일의 키가 있으면 기본값으로 설정 (마스킹되지 않은 경우)
        // API 키가 마스킹되어 있으면 빈 문자열로 표시
        if (this.config.google_api_key && !this.config.google_api_key.includes('...')) {
          // 이미 설정된 키가 있음
        } else {
          // .env에서 로드된 키는 이미 설정되어 있을 수 있음
        }
      } catch (error) {
        console.error('설정 로딩 실패:', error)
        alert('설정을 불러오는데 실패했습니다.')
      } finally {
        this.loading = false
      }
    },
    async loadAvailableModels() {
      // API 키가 있으면 모델 목록 로드
      const apiKey = this.config.google_api_key || ''
      if (this.config.model_type !== 'gemini') {
        return
      }
      
      this.loadingModels = true
      try {
        // API 키가 입력되어 있으면 쿼리 파라미터로 전달, 없으면 .env의 키 사용
        const params = apiKey ? { params: { api_key: apiKey } } : {}
        const response = await configAPI.getModels(params)
        this.availableModels = response.data.models || []
        // 현재 선택된 모델이 목록에 없으면 기본값 추가
        const currentModelExists = this.availableModels.some(m => m.name === this.config.gemini_model)
        if (!currentModelExists && this.config.gemini_model) {
          this.availableModels.unshift({
            name: this.config.gemini_model,
            description: '현재 선택된 모델'
          })
        }
      } catch (error) {
        console.error('모델 목록 로딩 실패:', error)
        // 에러가 발생해도 계속 진행 가능하도록
        this.availableModels = []
      } finally {
        this.loadingModels = false
      }
    },
    onApiKeyChange() {
      // API 키가 변경되면 모델 목록 다시 로드
      if (this.config.model_type === 'gemini' && this.config.google_api_key) {
        this.loadAvailableModels()
      }
    },
    onModelTypeChange() {
      this.testResult = null
      if (this.config.model_type === 'gemini') {
        this.loadAvailableModels()
      }
    },
    async testConnection() {
      this.testing = true
      this.testResult = null
      try {
        // 먼저 설정을 임시로 저장
        await configAPI.update(this.config)
        // 테스트 실행
        const response = await configAPI.test()
        this.testResult = {
          success: true,
          message: response.data.message || '연결 성공'
        }
      } catch (error) {
        this.testResult = {
          success: false,
          message: error.response?.data?.detail || error.message || '연결 실패'
        }
      } finally {
        this.testing = false
      }
    },
    async saveSettings() {
      this.saving = true
      try {
        await configAPI.update(this.config)
        alert('설정이 저장되었습니다.')
        this.testResult = null
      } catch (error) {
        console.error('설정 저장 실패:', error)
        alert('설정 저장에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.saving = false
      }
    },
    // 사용량 모니터링 메소드
    async loadUsageStats() {
      this.loadingUsage = true
      try {
        const response = await usageAPI.getStats(30)
        this.usageStats = response.data.stats
        this.recentLogs = response.data.recent_logs || []
      } catch (error) {
        console.error('사용량 통계 로딩 실패:', error)
        this.usageStats = null
        this.recentLogs = []
      } finally {
        this.loadingUsage = false
      }
    },
    async clearUsageLogs() {
      if (!confirm('모든 사용량 로그를 삭제하시겠습니까? 이 작업은 취소할 수 없습니다.')) {
        return
      }
      this.clearingLogs = true
      try {
        await usageAPI.clearLogs()
        await this.loadUsageStats()
        alert('로그가 초기화되었습니다.')
      } catch (error) {
        console.error('로그 초기화 실패:', error)
        alert('로그 초기화에 실패했습니다.')
      } finally {
        this.clearingLogs = false
      }
    },
    getOperationLabel(operation) {
      const labels = {
        'classify': '분류',
        'generate_description': '설명 생성',
        'generate_examples': '예시 생성',
        'review_category': '카테고리 검토',
        'review_all': '전체 검토'
      }
      return labels[operation] || operation
    },
    formatNumber(num) {
      if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
      if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
      return num.toString()
    },
    formatDate(dateStr) {
      const date = new Date(dateStr)
      return `${date.getMonth() + 1}/${date.getDate()}`
    },
    formatTime(dateStr) {
      if (!dateStr) return '-'
      const date = new Date(dateStr)
      return `${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`
    },
    getTokenBarWidth(type) {
      if (!this.usageStats) return '0%'
      const total = this.usageStats.total_input_tokens + this.usageStats.total_output_tokens
      if (total === 0) return '0%'
      const value = type === 'input' ? this.usageStats.total_input_tokens : this.usageStats.total_output_tokens
      return Math.min(100, (value / total) * 100) + '%'
    },
    getDailyBarHeight(count) {
      if (!this.usageStats || !this.usageStats.daily_usage) return '0%'
      const maxCount = Math.max(...this.usageStats.daily_usage.map(d => d.count), 1)
      return Math.min(100, (count / maxCount) * 100) + '%'
    }
  }
}
</script>

<style scoped>
.settings {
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

.settings-form {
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

.model-select-wrapper {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.model-select-wrapper .form-select {
  flex: 1;
}

.btn-refresh {
  padding: 0.5rem 0.75rem;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 5px;
  cursor: pointer;
  font-size: 1rem;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-refresh:hover:not(:disabled) {
  background: #5568d3;
  transform: translateY(-1px);
}

.btn-refresh:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.form-group input,
.form-select {
  padding: 0.75rem;
  border: 1px solid #ddd;
  border-radius: 5px;
  font-size: 1rem;
  font-family: inherit;
}

.form-group input:focus,
.form-select:focus {
  outline: none;
  border-color: #667eea;
}

.form-hint {
  color: #666;
  font-size: 0.85rem;
  margin-top: 0.25rem;
}

.model-settings {
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 5px;
  border-left: 4px solid #667eea;
}

.form-actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
  margin-top: 1rem;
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

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.test-result {
  margin-top: 1rem;
  padding: 1rem;
  border-radius: 5px;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.test-result.success {
  background: #d4edda;
  color: #155724;
  border: 1px solid #c3e6cb;
}

.test-result.error {
  background: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.info-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.info-list li {
  display: flex;
  justify-content: space-between;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 5px;
}

.info-list strong {
  color: #555;
}

.info-note {
  margin-top: 1.5rem;
  padding: 1rem;
  background: #fff3cd;
  border-left: 4px solid #ffc107;
  border-radius: 5px;
}

.info-note p {
  margin: 0;
  color: #856404;
  font-size: 0.9rem;
  line-height: 1.5;
}

/* 사용량 모니터링 스타일 */
.usage-card {
  margin-top: 1rem;
}

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.card-header-row h3 {
  margin: 0;
}

.loading-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 3rem;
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

.usage-content {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.usage-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 1rem;
}

.stat-card {
  background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
  border-radius: 12px;
  padding: 1.5rem;
  text-align: center;
  border: 1px solid #e0e0e0;
}

.stat-card.success {
  background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
  border-color: #c3e6cb;
}

.stat-card.error {
  background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%);
  border-color: #f5c6cb;
}

.stat-card.cost {
  background: linear-gradient(135deg, #cce5ff 0%, #b8daff 100%);
  border-color: #b8daff;
}

.stat-value {
  font-size: 1.8rem;
  font-weight: 700;
  color: #333;
  margin-bottom: 0.25rem;
}

.stat-label {
  font-size: 0.85rem;
  color: #666;
}

.token-usage h4,
.operation-stats h4,
.daily-chart h4,
.recent-logs h4 {
  margin-bottom: 1rem;
  color: #333;
  font-size: 1.1rem;
}

.token-bars {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.token-bar {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.token-label {
  width: 40px;
  font-size: 0.9rem;
  color: #666;
}

.bar-container {
  flex: 1;
  height: 24px;
  background: #f0f0f0;
  border-radius: 12px;
  overflow: hidden;
}

.bar {
  height: 100%;
  border-radius: 12px;
  transition: width 0.5s ease;
}

.bar.input {
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
}

.bar.output {
  background: linear-gradient(90deg, #f093fb 0%, #f5576c 100%);
}

.token-count {
  width: 60px;
  text-align: right;
  font-weight: 600;
  color: #333;
}

.operation-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.operation-item {
  display: flex;
  align-items: center;
  padding: 0.75rem 1rem;
  background: #f8f9fa;
  border-radius: 8px;
  gap: 1rem;
}

.op-name {
  flex: 1;
  font-weight: 500;
  color: #333;
}

.op-count {
  color: #667eea;
  font-weight: 600;
}

.op-cost {
  color: #28a745;
  font-weight: 600;
  min-width: 80px;
  text-align: right;
}

.daily-chart .chart-container {
  display: flex;
  align-items: flex-end;
  gap: 0.5rem;
  height: 120px;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.chart-bar-wrapper {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.chart-bar {
  width: 100%;
  max-width: 40px;
  background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
  border-radius: 4px 4px 0 0;
  position: relative;
  min-height: 4px;
  transition: height 0.3s ease;
}

.chart-bar:hover .bar-tooltip {
  opacity: 1;
}

.bar-tooltip {
  position: absolute;
  top: -24px;
  left: 50%;
  transform: translateX(-50%);
  background: #333;
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.75rem;
  white-space: nowrap;
  opacity: 0;
  transition: opacity 0.2s;
}

.chart-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #666;
}

.logs-table-container {
  overflow-x: auto;
  border-radius: 8px;
  border: 1px solid #e0e0e0;
}

.logs-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}

.logs-table th,
.logs-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #e0e0e0;
}

.logs-table th {
  background: #f8f9fa;
  font-weight: 600;
  color: #333;
}

.logs-table tbody tr:hover {
  background: #f8f9ff;
}

.status-badge {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.8rem;
  font-weight: 500;
}

.status-badge.success {
  background: #d4edda;
  color: #155724;
}

.status-badge.error {
  background: #f8d7da;
  color: #721c24;
}

.usage-actions {
  display: flex;
  justify-content: flex-end;
  padding-top: 1rem;
  border-top: 1px solid #e0e0e0;
}

.btn-danger {
  background: #dc3545;
  color: white;
}

.btn-danger:hover:not(:disabled) {
  background: #c82333;
}

.no-usage {
  text-align: center;
  padding: 3rem;
  color: #666;
}

.no-usage p {
  margin: 0;
}
</style>
