import axios from 'axios'

// Docker 환경에서는 nginx가 프록시하므로 상대 경로 사용
// 개발 환경에서는 환경 변수 또는 기본값 사용
const baseURL = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000' : '')

const api = axios.create({
  baseURL: baseURL,
  headers: {
    'Content-Type': 'application/json'
  }
})

export const categoryAPI = {
  getAll: () => api.get('/api/categories/all'),  // 모든 카테고리 (분류용)
  getByOntology: (ontologyId) => api.get(`/api/categories/ontology/${ontologyId}`),
  getById: (id) => api.get(`/api/categories/${id}`),
  create: (data) => api.post('/api/categories/', data),
  update: (id, data) => api.put(`/api/categories/${id}`, data),
  delete: (id) => api.delete(`/api/categories/${id}`),
  generateDescription: (categoryName, existingDescription) => api.post('/api/categories/generate-description', {
    category_name: categoryName,
    existing_description: existingDescription || null
  }),
  generateExamples: (categoryName, description, existingExamples) => api.post('/api/categories/generate-examples', {
    category_name: categoryName,
    description: description || null,
    existing_examples: existingExamples || null
  }),
  review: (categoryId, category) => api.post('/api/categories/review', {
    category_id: categoryId || null,
    category: category
  }),
  reviewAll: (ontologyId, categories) => api.post('/api/categories/review-all', {
    ontology_id: ontologyId,
    categories: categories
  })
}

export const ontologyAPI = {
  getAll: () => api.get('/api/ontologies/'),
  getById: (id) => api.get(`/api/ontologies/${id}`),
  create: (data) => api.post('/api/ontologies/', data),
  update: (id, data) => api.put(`/api/ontologies/${id}`, data),
  delete: (id) => api.delete(`/api/ontologies/${id}`)
}

export const classifyAPI = {
  classify: (text, categories) => api.post('/api/classify/', {
    text,
    categories
  })
}

export const configAPI = {
  get: () => api.get('/api/config/'),
  update: (data) => api.put('/api/config/', data),
  test: () => api.post('/api/config/test'),
  getModels: (params = {}) => api.get('/api/config/models', params)
}

export const dataAPI = {
  upload: (formData, name) => {
    if (name) {
      formData.append('name', name)
    }
    return api.post('/api/data/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },
  getAll: () => api.get('/api/data/'),
  getById: (id) => api.get(`/api/data/${id}`),
  getRows: (datasetId, page = 1, pageSize = 100) => 
    api.get(`/api/data/${datasetId}/rows`, {
      params: { page, page_size: pageSize }
    }),
  delete: (id) => api.delete(`/api/data/${id}`),
  // 분류 관련 API
  classifyRows: (datasetId, ontologyId, sourceColumn, options = {}) => 
    api.post('/api/data/classify-rows', {
      dataset_id: datasetId,
      ontology_id: ontologyId,
      source_column: sourceColumn,
      result_column: options.resultColumn || '분류_결과',
      confidence_column: options.confidenceColumn || '분류_신뢰도',
      row_ids: options.rowIds || null,
      batch_size: options.batchSize || 5
    }),
  getClassificationPreview: (datasetId, sourceColumn, limit = 5) =>
    api.get(`/api/data/${datasetId}/classification-preview`, {
      params: { source_column: sourceColumn, limit }
    }),
  
  // RAG 문서 관련 API
  uploadDocuments: (formData, name) => {
    if (name) {
      formData.append('name', name)
    }
    return api.post('/api/data/upload-documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },
  chunkDocuments: (datasetId, chunkSize = 500, chunkOverlap = 50) =>
    api.post('/api/data/chunk-documents', {
      dataset_id: datasetId,
      chunk_size: chunkSize,
      chunk_overlap: chunkOverlap
    }),
  getChunks: (datasetId, page = 1, pageSize = 50) =>
    api.get(`/api/data/${datasetId}/chunks`, {
      params: { page, page_size: pageSize }
    }),
  getChunkStats: (datasetId) =>
    api.get(`/api/data/${datasetId}/chunk-stats`),
  classifyChunks: (datasetId, ontologyId, batchSize = 5) =>
    api.post('/api/data/classify-chunks', {
      dataset_id: datasetId,
      ontology_id: ontologyId,
      batch_size: batchSize
    })
}

export const usageAPI = {
  getStats: (days = 30) => api.get('/api/usage/stats', { params: { days } }),
  clearLogs: () => api.delete('/api/usage/logs')
}

// RAG API
export const ragAPI = {
  // RAG 구성
  createConfig: (data) => api.post('/api/rag/configs', data),
  getConfigs: (datasetId = null) => 
    api.get('/api/rag/configs', { params: datasetId ? { dataset_id: datasetId } : {} }),
  getConfig: (configId) => api.get(`/api/rag/configs/${configId}`),
  updateConfig: (configId, data) => api.put(`/api/rag/configs/${configId}`, null, { params: data }),
  deleteConfig: (configId) => api.delete(`/api/rag/configs/${configId}`),
  
  // 벡터화
  vectorize: (ragConfigId) => api.post('/api/rag/vectorize', { rag_config_id: ragConfigId }),
  
  // RAG 쿼리
  query: (ragConfigId, queryText, mode = 'basic', topK = 5) => 
    api.post('/api/rag/query', {
      rag_config_id: ragConfigId,
      query: queryText,
      mode: mode,
      top_k: topK
    }),
  
  // AI 키 (가이드)
  aiReview: (ragConfigId) => api.post('/api/rag/ai-review', { rag_config_id: ragConfigId }),
  
  // 쿼리 히스토리
  getHistory: (configId, limit = 20) => 
    api.get(`/api/rag/configs/${configId}/history`, { params: { limit } }),
  
  // RAG 콘텐츠 강화
  enhanceChunks: (data) => api.post('/api/rag/enhance-chunks', data),
  getEnhancementProgress: (configId) => api.get(`/api/rag/configs/${configId}/enhancement-progress`)
}

// Compass (지식 그래프) API
export const compassAPI = {
  // 그래프 데이터
  getGraph: (ontologyId = null) => 
    api.get('/api/compass/graph', { params: ontologyId ? { ontology_id: ontologyId } : {} }),
  getOntologyGraph: (ontologyId) => 
    api.get(`/api/compass/graph/ontology/${ontologyId}`),
  
  // 엣지(관계) CRUD
  getEdges: (ontologyId = null) => 
    api.get('/api/compass/edges', { params: ontologyId ? { ontology_id: ontologyId } : {} }),
  createEdge: (data) => api.post('/api/compass/edges', data),
  updateEdge: (edgeId, data) => api.put(`/api/compass/edges/${edgeId}`, data),
  deleteEdge: (edgeId) => api.delete(`/api/compass/edges/${edgeId}`),
  
  // 관계 유형
  getRelationTypes: () => api.get('/api/compass/relation-types'),
  
  // 인사이트 추적
  traceInsight: (targetCategoryId, ontologyId = null) => 
    api.post('/api/compass/trace', {
      target_category_id: targetCategoryId,
      ontology_id: ontologyId
    }),
  
  // AI 자동 관계 생성
  autoGenerateEdges: (ontologyId) => 
    api.post('/api/compass/auto-edge', null, { params: { ontology_id: ontologyId } }),
  
  // 인사이트 리포트
  getReports: (ontologyId = null, limit = 20) => 
    api.get('/api/compass/reports', { params: { ontology_id: ontologyId, limit } }),
  deleteReport: (reportId) => api.delete(`/api/compass/reports/${reportId}`),
  
  // --- Archipelago (온톨로지 간 연결) ---
  
  // World Map (광역 지도)
  getWorldMap: () => api.get('/api/compass/world-map'),
  analyzeOntologyRelations: () => api.post('/api/compass/world-map/analyze-relations'),
  
  // Cross-Ontology Edge (Bridge)
  getCrossEdges: (ontologyId = null) => 
    api.get('/api/compass/cross-edges', { params: ontologyId ? { ontology_id: ontologyId } : {} }),
  createCrossEdge: (data) => api.post('/api/compass/cross-edges', data),
  deleteCrossEdge: (edgeId) => api.delete(`/api/compass/cross-edges/${edgeId}`),
  approveCrossEdge: (edgeId, approved) => 
    api.put(`/api/compass/cross-edges/${edgeId}/approve`, null, { params: { approved } }),
  
  // AI Diplomat
  aiDiplomat: (ontologyId1, ontologyId2) => 
    api.post('/api/compass/ai-diplomat', {
      ontology_id_1: ontologyId1,
      ontology_id_2: ontologyId2
    }),
  
  // Common Anchor (공통 닻)
  getAnchors: () => api.get('/api/compass/anchors'),
  createAnchor: (data) => api.post('/api/compass/anchors', data),
  deleteAnchor: (anchorId) => api.delete(`/api/compass/anchors/${anchorId}`),
  
  // Bridge View
  getBridgeGraph: (ontologyId1, ontologyId2) => 
    api.get('/api/compass/bridge-graph', { 
      params: { ontology_id_1: ontologyId1, ontology_id_2: ontologyId2 } 
    }),
  
  // 크로스 관계 유형
  getCrossRelationTypes: () => api.get('/api/compass/cross-relation-types')
}
