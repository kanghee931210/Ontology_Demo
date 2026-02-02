<template>
  <div class="compass">
    <div class="page-header">
      <div class="header-left">
        <h2>🧭 캠퍼스 (Compass)</h2>
        <p>온톨로지 간의 관계를 시각화하고 인사이트를 발견하세요</p>
      </div>
      <div class="view-toggle">
        <button 
          :class="['toggle-btn', { active: viewMode === 'graph' }]" 
          @click="viewMode = 'graph'"
        >
          🔍 상세 그래프
        </button>
        <button 
          :class="['toggle-btn', { active: viewMode === 'world' }]" 
          @click="switchToWorldMap"
        >
          🗺️ 월드맵
        </button>
      </div>
    </div>

    <!-- ===================== 상세 그래프 뷰 ===================== -->
    <div v-if="viewMode === 'graph'" class="graph-view">
      <div class="graph-controls">
        <select v-model="selectedOntologyId" @change="loadGraphData" class="form-select">
          <option value="">전체 보기</option>
          <option v-for="ont in ontologies" :key="ont.id" :value="ont.id">
            {{ ont.name }}
          </option>
        </select>
        <div class="zoom-controls">
          <button @click="zoomIn" class="zoom-btn">➕</button>
          <span class="zoom-level">{{ Math.round(zoom * 100) }}%</span>
          <button @click="zoomOut" class="zoom-btn">➖</button>
          <button @click="resetZoom" class="zoom-btn">↺</button>
        </div>
        <button @click="autoGenerateEdges" class="btn btn-ai" :disabled="!selectedOntologyId || generatingEdges">
          <span :class="{ 'spinning': generatingEdges }">🔮</span>
          {{ generatingEdges ? '분석 중...' : 'AI 자동 관계' }}
        </button>
      </div>

      <div class="graph-container" ref="graphContainer"
           @wheel.prevent="handleWheel"
           @mousedown="startPan"
           @mousemove="doPan"
           @mouseup="endPan"
           @mouseleave="endPan">
        <div v-if="loading" class="loading-overlay">
          <div class="loading-spinner"></div>
          <p>그래프 로딩 중...</p>
        </div>
        
        <svg v-else :width="canvasWidth" :height="canvasHeight" class="graph-svg"
             :style="{ transform: `translate(${panX}px, ${panY}px) scale(${zoom})`, transformOrigin: 'center center' }">
          <!-- 화살표 마커 -->
          <defs>
            <marker id="arrow-causes" viewBox="0 0 10 10" refX="28" refY="5"
              markerWidth="4" markerHeight="4" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#e74c3c" />
            </marker>
            <marker id="arrow-leads_to" viewBox="0 0 10 10" refX="28" refY="5"
              markerWidth="4" markerHeight="4" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#3498db" />
            </marker>
            <marker id="arrow-relates_to" viewBox="0 0 10 10" refX="28" refY="5"
              markerWidth="4" markerHeight="4" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#95a5a6" />
            </marker>
            <marker id="arrow-prevents" viewBox="0 0 10 10" refX="28" refY="5"
              markerWidth="4" markerHeight="4" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#27ae60" />
            </marker>
            <marker id="arrow-same_as" viewBox="0 0 10 10" refX="28" refY="5"
              markerWidth="4" markerHeight="4" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#9b59b6" />
            </marker>
            <!-- 중앙 그라데이션 -->
            <radialGradient id="centerGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="#667eea" stop-opacity="0.2"/>
              <stop offset="100%" stop-color="#667eea" stop-opacity="0"/>
            </radialGradient>
          </defs>
          
          <!-- 중앙 온톨로지 이름 영역 -->
          <g class="center-ontology" :transform="'translate(' + canvasWidth/2 + ',' + canvasHeight/2 + ')'">
            <circle r="100" fill="url(#centerGlow)" class="center-glow"/>
            <circle r="70" fill="white" stroke="#667eea" stroke-width="2" fill-opacity="0.9" class="center-circle"/>
            <text dy="-0.3em" text-anchor="middle" class="center-title">
              {{ currentOntologyName }}
            </text>
            <text dy="1.2em" text-anchor="middle" class="center-count">
              {{ graphData.nodes.length }}개 카테고리
            </text>
          </g>
          
          <!-- 링크 -->
          <g class="links">
            <g v-for="link in graphData.links" :key="'link-' + link.source + '-' + link.target"
               class="link-group"
               :class="{ 'selected': selectedEdge && selectedEdge.source === link.source && selectedEdge.target === link.target }"
               @click.stop="selectEdge(link)">
              <!-- 투명한 넓은 선 (클릭 영역) -->
              <line
                :x1="getNodePosition(link.source).x"
                :y1="getNodePosition(link.source).y"
                :x2="getNodePosition(link.target).x"
                :y2="getNodePosition(link.target).y"
                stroke="rgba(100,126,234,0.01)"
                stroke-width="25"
                class="link-hitarea"
                style="pointer-events: stroke; cursor: pointer;"
              />
              <!-- 실제 보이는 선 -->
              <line
                :x1="getNodePosition(link.source).x"
                :y1="getNodePosition(link.source).y"
                :x2="getNodePosition(link.target).x"
                :y2="getNodePosition(link.target).y"
                :stroke="getRelationColor(link.label)"
                :stroke-width="selectedEdge && selectedEdge.source === link.source && selectedEdge.target === link.target ? 3 : 1.5"
                :stroke-opacity="selectedEdge && selectedEdge.source === link.source && selectedEdge.target === link.target ? 0.8 : 0.4"
                :marker-end="'url(#arrow-' + link.label + ')'"
                class="link-line"
              />
              <!-- 관계 라벨 (선택 시 표시) -->
              <text v-if="selectedEdge && selectedEdge.source === link.source && selectedEdge.target === link.target"
                :x="(getNodePosition(link.source).x + getNodePosition(link.target).x) / 2"
                :y="(getNodePosition(link.source).y + getNodePosition(link.target).y) / 2 - 10"
                text-anchor="middle"
                class="link-label-visible"
                :fill="getRelationColor(link.label)"
              >
                {{ getRelationLabel(link.label) }}
              </text>
            </g>
          </g>
          
          <!-- 연결 중인 라인 (드래그로 연결할 때) -->
          <line v-if="isConnecting && connectingLine"
            :x1="connectingLine.x1"
            :y1="connectingLine.y1"
            :x2="connectingLine.x2"
            :y2="connectingLine.y2"
            stroke="#667eea"
            stroke-width="3"
            stroke-dasharray="8,4"
            class="connecting-line"
          />
          
          <!-- 노드 -->
          <g class="nodes">
            <g v-for="node in graphData.nodes" :key="'node-' + node.id" 
               class="node-group"
               :class="{ 
                 'dragging': draggingNode === node.id,
                 'selected': selectedNode && selectedNode.id === node.id,
                 'highlighted': highlightedNode === node.id,
                 'connect-target': isConnecting && connectingFrom !== node.id
               }"
               @mousedown.stop="startNodeDrag($event, node)"
               @dblclick.stop="openNodeDetail(node)"
               @mouseenter="hoverNode = node.id"
               @mouseleave="hoverNode = null">
              
              <!-- 메인 노드 -->
              <circle
                :cx="getNodePosition(node.id).x"
                :cy="getNodePosition(node.id).y"
                :r="getNodeRadius(node)"
                :fill="getNodeColor(node.group)"
                :stroke="getNodeStroke(node)"
                :stroke-width="getNodeStrokeWidth(node)"
                class="node-circle"
              />
              <!-- 노드 라벨 -->
              <text 
                :x="getNodePosition(node.id).x"
                :y="getNodePosition(node.id).y"
                dy=".35em" 
                text-anchor="middle" 
                class="node-label"
                :font-size="hoverNode === node.id ? '13px' : '11px'"
              >
                {{ truncateLabel(node.label, hoverNode === node.id ? 20 : 10) }}
              </text>
              
              <!-- 연결 버튼 (호버 시 표시) -->
              <g v-if="hoverNode === node.id && !draggingNode && !isConnecting"
                 class="connect-button"
                 @mousedown.stop="startConnectFromNode($event, node)">
                <circle
                  :cx="getNodePosition(node.id).x + getNodeRadius(node) + 15"
                  :cy="getNodePosition(node.id).y"
                  r="14"
                  fill="#667eea"
                  stroke="white"
                  stroke-width="2"
                />
                <text 
                  :x="getNodePosition(node.id).x + getNodeRadius(node) + 15"
                  :y="getNodePosition(node.id).y"
                  dy=".35em"
                  text-anchor="middle"
                  fill="white"
                  font-size="16px"
                  font-weight="bold"
                  style="pointer-events: none;"
                >+</text>
              </g>
            </g>
          </g>
        </svg>
        
        <!-- 모드 표시 -->
        <div v-if="isConnecting" class="mode-indicator connecting">
          🔗 연결 모드 - 다른 노드를 클릭하여 연결하세요 (ESC 취소)
        </div>
        <div v-else-if="draggingNode" class="mode-indicator dragging">
          ✋ 드래그 중 - 원하는 위치에 놓으세요
        </div>
      </div>
      
      <!-- 연결 관계 선택 모달 -->
      <div v-if="showEdgeModal" class="edge-modal-overlay" @click="cancelEdgeCreation">
        <div class="edge-modal" @click.stop>
          <h3>🔗 관계 생성</h3>
          <p class="edge-info">
            <span class="from-node">{{ getNodeName(pendingEdge?.source) }}</span>
            <span class="arrow">→</span>
            <span class="to-node">{{ getNodeName(pendingEdge?.target) }}</span>
          </p>
          <div class="relation-options">
            <button v-for="rel in relationTypes" :key="rel.value"
              class="relation-btn"
              :style="{ borderColor: getRelationColor(rel.value) }"
              @click="createEdgeWithType(rel.value)">
              {{ rel.label }}
            </button>
          </div>
          <button class="cancel-btn" @click="cancelEdgeCreation">취소</button>
        </div>
      </div>

      <!-- 노드 상세 패널 -->
      <div v-if="selectedNode && !isConnecting" class="node-detail-panel">
        <div class="panel-header">
          <div class="node-badge" :style="{ background: getNodeColor(selectedNode.group) }">
            {{ selectedNode.label.substring(0, 2) }}
          </div>
          <div class="header-info">
            <h3>{{ selectedNode.label }}</h3>
            <span class="node-id">ID: {{ selectedNode.id }}</span>
          </div>
          <button @click="selectedNode = null" class="close-btn">&times;</button>
        </div>
        
        <div class="panel-content">
          <!-- 설명 -->
          <div class="info-section">
            <label>설명</label>
            <p v-if="selectedNode.description" class="description">{{ selectedNode.description }}</p>
            <p v-else class="no-data">설명이 없습니다</p>
          </div>
          
          <!-- 연결된 노드 -->
          <div class="info-section">
            <label>연결된 카테고리 ({{ getConnectedNodes(selectedNode.id).length }})</label>
            <div v-if="getConnectedNodes(selectedNode.id).length > 0" class="connected-list">
              <div v-for="conn in getConnectedNodes(selectedNode.id)" :key="conn.id" 
                   class="connected-item"
                   @click="jumpToNode(conn.node)">
                <span class="conn-direction">{{ conn.direction }}</span>
                <span class="conn-name">{{ conn.node.label }}</span>
                <span class="conn-type" :style="{ color: getRelationColor(conn.type) }">{{ conn.type }}</span>
              </div>
            </div>
            <p v-else class="no-data">연결된 카테고리가 없습니다</p>
          </div>
          
          <!-- 액션 버튼들 -->
          <div class="action-buttons">
            <button @click="startConnectFromPanel" class="action-btn connect">
              🔗 연결하기
            </button>
            <button @click="traceInsight" class="action-btn insight" :disabled="tracing">
              <span :class="{ 'spinning': tracing }">🔑</span>
              {{ tracing ? '추적 중...' : '인사이트' }}
            </button>
            <button @click="openEditModal" class="action-btn edit">
              ✏️ 수정
            </button>
            <button @click="confirmDeleteNode" class="action-btn delete">
              🗑️ 삭제
            </button>
          </div>
          
          <!-- 인사이트 결과 -->
          <div v-if="insightResult" class="insight-box">
            <h4>⚓ 인사이트 결과</h4>
            <p>{{ insightResult.summary }}</p>
          </div>
        </div>
      </div>
      
      <!-- 노드 수정 모달 -->
      <div v-if="showEditModal" class="modal-overlay" @click="closeEditModal">
        <div class="edit-modal" @click.stop>
          <h3>✏️ 카테고리 수정</h3>
          <div class="form-group">
            <label>이름</label>
            <input v-model="editForm.name" type="text" class="form-input" />
          </div>
          <div class="form-group">
            <label>설명</label>
            <textarea v-model="editForm.description" class="form-textarea" rows="3"></textarea>
          </div>
          <div class="modal-actions">
            <button @click="saveNodeEdit" class="btn btn-primary">저장</button>
            <button @click="closeEditModal" class="btn btn-secondary">취소</button>
          </div>
        </div>
      </div>
      
      <!-- 삭제 확인 모달 -->
      <div v-if="showDeleteConfirm" class="modal-overlay" @click="showDeleteConfirm = false">
        <div class="delete-modal" @click.stop>
          <h3>🗑️ 카테고리 삭제</h3>
          <p>정말로 <strong>{{ selectedNode?.label }}</strong>을(를) 삭제하시겠습니까?</p>
          <p class="warning">이 작업은 되돌릴 수 없으며, 연결된 모든 관계도 삭제됩니다.</p>
          <div class="modal-actions">
            <button @click="deleteNode" class="btn btn-danger">삭제</button>
            <button @click="showDeleteConfirm = false" class="btn btn-secondary">취소</button>
          </div>
        </div>
      </div>
      
      <!-- 엣지(연결선) 상세 패널 -->
      <div v-if="selectedEdge && !selectedNode" class="edge-detail-panel">
        <div class="panel-header">
          <div class="edge-icon">🔗</div>
          <div class="header-info">
            <h3>연결 정보</h3>
            <span class="edge-type" :style="{ color: getRelationColor(selectedEdge.label) }">
              {{ getRelationLabel(selectedEdge.label) }}
            </span>
          </div>
          <button @click="selectedEdge = null" class="close-btn">&times;</button>
        </div>
        
        <div class="panel-content">
          <!-- 연결 정보 -->
          <div class="edge-connection">
            <div class="edge-node from" @click="jumpToNodeById(selectedEdge.source)">
              <span class="node-label">{{ getNodeName(selectedEdge.source) }}</span>
            </div>
            <div class="edge-arrow" :style="{ color: getRelationColor(selectedEdge.label) }">→</div>
            <div class="edge-node to" @click="jumpToNodeById(selectedEdge.target)">
              <span class="node-label">{{ getNodeName(selectedEdge.target) }}</span>
            </div>
          </div>
          
          <!-- 관계 유형 -->
          <div class="info-section">
            <label>관계 유형</label>
            <div class="relation-badge" :style="{ background: getRelationColor(selectedEdge.label) }">
              {{ getRelationLabel(selectedEdge.label) }}
            </div>
          </div>
          
          <!-- 액션 버튼들 -->
          <div class="action-buttons">
            <button @click="openEdgeEditModal" class="action-btn edit">
              ✏️ 관계 변경
            </button>
            <button @click="confirmDeleteEdge" class="action-btn delete">
              🗑️ 연결 삭제
            </button>
          </div>
        </div>
      </div>
      
      <!-- 엣지 수정 모달 -->
      <div v-if="showEdgeEditModal" class="modal-overlay" @click="closeEdgeEditModal">
        <div class="edit-modal" @click.stop>
          <h3>✏️ 연결 관계 변경</h3>
          <div class="edge-preview">
            <span>{{ getNodeName(selectedEdge?.source) }}</span>
            <span class="arrow">→</span>
            <span>{{ getNodeName(selectedEdge?.target) }}</span>
          </div>
          <div class="form-group">
            <label>관계 유형</label>
            <div class="relation-select">
              <button v-for="rel in relationTypes" :key="rel.value"
                class="relation-option"
                :class="{ active: edgeEditForm.relationType === rel.value }"
                :style="{ 
                  borderColor: edgeEditForm.relationType === rel.value ? getRelationColor(rel.value) : '#ddd',
                  background: edgeEditForm.relationType === rel.value ? getRelationColor(rel.value) + '15' : 'white'
                }"
                @click="edgeEditForm.relationType = rel.value">
                {{ rel.label }}
              </button>
            </div>
          </div>
          <div class="modal-actions">
            <button @click="saveEdgeEdit" class="btn btn-primary">저장</button>
            <button @click="closeEdgeEditModal" class="btn btn-secondary">취소</button>
          </div>
        </div>
      </div>
      
      <!-- 엣지 삭제 확인 모달 -->
      <div v-if="showEdgeDeleteConfirm" class="modal-overlay" @click="showEdgeDeleteConfirm = false">
        <div class="delete-modal" @click.stop>
          <h3>🗑️ 연결 삭제</h3>
          <p>
            <strong>{{ getNodeName(selectedEdge?.source) }}</strong> → 
            <strong>{{ getNodeName(selectedEdge?.target) }}</strong> 연결을 삭제하시겠습니까?
          </p>
          <div class="modal-actions">
            <button @click="deleteEdge" class="btn btn-danger">삭제</button>
            <button @click="showEdgeDeleteConfirm = false" class="btn btn-secondary">취소</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ===================== 월드맵 뷰 ===================== -->
    <div v-if="viewMode === 'world'" class="world-view">
      <!-- 월드맵 헤더 -->
      <div class="world-header">
        <div class="header-title">
          <h2>🗺️ 온톨로지 월드맵</h2>
          <p>온톨로지 간의 의미적 관계를 시각화합니다</p>
        </div>
        <button @click="analyzeRelations" class="btn btn-analyze" :disabled="analyzingRelations">
          <span :class="{ 'spinning': analyzingRelations }">🔍</span>
          {{ analyzingRelations ? 'AI 분석 중...' : 'AI 관계 분석' }}
        </button>
      </div>
      
      <div class="world-container" ref="worldContainer"
           @wheel.prevent="handleWheel">
        <svg :width="canvasWidth" :height="canvasHeight" class="world-svg"
             :style="{ transform: `scale(${zoom})` }">
          <defs>
            <!-- 연결선 그라데이션 -->
            <linearGradient v-for="link in worldMapData.links" 
              :key="'grad-' + link.source_ontology_id + '-' + link.target_ontology_id"
              :id="'linkGrad-' + link.source_ontology_id + '-' + link.target_ontology_id"
              gradientUnits="userSpaceOnUse"
              :x1="getClusterPosition(link.source_ontology_id).x"
              :y1="getClusterPosition(link.source_ontology_id).y"
              :x2="getClusterPosition(link.target_ontology_id).x"
              :y2="getClusterPosition(link.target_ontology_id).y">
              <stop offset="0%" :stop-color="getNodeColor(link.source_ontology_id)"/>
              <stop offset="100%" :stop-color="getNodeColor(link.target_ontology_id)"/>
            </linearGradient>
            
            <!-- 클러스터 그림자 -->
            <filter id="clusterShadow" x="-50%" y="-50%" width="200%" height="200%">
              <feDropShadow dx="0" dy="4" stdDeviation="8" flood-color="rgba(0,0,0,0.2)"/>
            </filter>
            
            <!-- 클러스터 발광 효과 -->
            <filter id="clusterGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="6" result="blur"/>
              <feMerge>
                <feMergeNode in="blur"/>
                <feMergeNode in="SourceGraphic"/>
              </feMerge>
            </filter>
          </defs>
          
          <!-- 배경 그리드 -->
          <g class="world-grid" opacity="0.1">
            <line v-for="i in 20" :key="'h-'+i" :x1="0" :y1="i * 50" :x2="canvasWidth" :y2="i * 50" stroke="#667eea" stroke-width="1"/>
            <line v-for="i in 32" :key="'v-'+i" :x1="i * 50" :y1="0" :x2="i * 50" :y2="canvasHeight" stroke="#667eea" stroke-width="1"/>
          </g>
          
          <!-- 클러스터 간 연결선 -->
          <g class="cluster-links">
            <g v-for="link in worldMapData.links" :key="'link-' + link.source_ontology_id + '-' + link.target_ontology_id"
               class="cluster-link-group"
               :class="{ 'selected': selectedWorldLink === link }"
               @click.stop="selectWorldLink(link)">
              <!-- 히트 영역 -->
              <line
                :x1="getClusterPosition(link.source_ontology_id).x"
                :y1="getClusterPosition(link.source_ontology_id).y"
                :x2="getClusterPosition(link.target_ontology_id).x"
                :y2="getClusterPosition(link.target_ontology_id).y"
                stroke="transparent"
                stroke-width="20"
                style="cursor: pointer; pointer-events: stroke;"
              />
              <!-- 실제 연결선 -->
              <line
                :x1="getClusterPosition(link.source_ontology_id).x"
                :y1="getClusterPosition(link.source_ontology_id).y"
                :x2="getClusterPosition(link.target_ontology_id).x"
                :y2="getClusterPosition(link.target_ontology_id).y"
                :stroke="'url(#linkGrad-' + link.source_ontology_id + '-' + link.target_ontology_id + ')'"
                :stroke-width="link.width || 3"
                :stroke-opacity="selectedWorldLink === link ? 1 : 0.6"
                stroke-linecap="round"
                class="cluster-link"
              />
              <!-- 유사도 라벨 -->
              <g v-if="link.similarity"
                 :transform="'translate(' + 
                   ((getClusterPosition(link.source_ontology_id).x + getClusterPosition(link.target_ontology_id).x) / 2) + ',' + 
                   ((getClusterPosition(link.source_ontology_id).y + getClusterPosition(link.target_ontology_id).y) / 2) + ')'">
                <rect x="-25" y="-12" width="50" height="24" rx="12" 
                      :fill="getSimilarityColor(link.similarity)" fill-opacity="0.9"/>
                <text text-anchor="middle" dy=".35em" fill="white" font-size="11" font-weight="600">
                  {{ Math.round(link.similarity * 100) }}%
                </text>
              </g>
            </g>
          </g>
          
          <!-- 온톨로지 클러스터 -->
          <g class="clusters">
            <g v-for="cluster in worldMapData.clusters" :key="cluster.id"
               class="cluster-group"
               :class="{ 'selected': selectedCluster && selectedCluster.id === cluster.id }"
               :transform="'translate(' + getClusterPosition(cluster.id).x + ',' + getClusterPosition(cluster.id).y + ')'"
               @click.stop="selectCluster(cluster)"
               @dblclick.stop="goToOntologyDetail(cluster)">
              
              <!-- 외부 발광 링 -->
              <circle
                :r="cluster.size + 15"
                :fill="getNodeColor(cluster.id)"
                fill-opacity="0.15"
                class="cluster-glow"
              />
              
              <!-- 메인 클러스터 원 -->
              <circle
                :r="cluster.size"
                :fill="getNodeColor(cluster.id)"
                fill-opacity="0.9"
                filter="url(#clusterShadow)"
                class="cluster-circle"
              />
              
              <!-- 내부 하이라이트 -->
              <circle
                :r="cluster.size * 0.7"
                fill="white"
                fill-opacity="0.1"
              />
              
              <!-- 클러스터 이름 -->
              <text dy="-0.5em" text-anchor="middle" class="cluster-label">
                {{ cluster.name }}
              </text>
              
              <!-- 카테고리 수 -->
              <text dy="1.2em" text-anchor="middle" class="cluster-count">
                {{ cluster.category_count }}개 카테고리
              </text>
              
              <!-- 설명 (있는 경우) -->
              <text v-if="cluster.description" dy="2.8em" text-anchor="middle" class="cluster-desc">
                {{ truncateLabel(cluster.description, 20) }}
              </text>
            </g>
          </g>
        </svg>
      </div>
      
      <!-- 선택된 클러스터 정보 패널 -->
      <div v-if="selectedCluster" class="world-info-panel">
        <div class="panel-header">
          <div class="cluster-icon" :style="{ background: getNodeColor(selectedCluster.id) }">🏝️</div>
          <div class="header-info">
            <h3>{{ selectedCluster.name }}</h3>
            <span class="cluster-stats">{{ selectedCluster.category_count }}개 카테고리</span>
          </div>
          <button @click="selectedCluster = null" class="close-btn">&times;</button>
        </div>
        <div class="panel-content">
          <p v-if="selectedCluster.description" class="description">{{ selectedCluster.description }}</p>
          <p v-else class="no-data">설명이 없습니다</p>
          
          <div class="connected-ontologies">
            <h4>연결된 온톨로지</h4>
            <div v-for="conn in getConnectedOntologies(selectedCluster.id)" :key="conn.id" 
                 class="connected-item" @click="jumpToCluster(conn)">
              <span class="conn-color" :style="{ background: getNodeColor(conn.id) }"></span>
              <span class="conn-name">{{ conn.name }}</span>
              <span v-if="conn.similarity" class="conn-similarity">{{ Math.round(conn.similarity * 100) }}%</span>
            </div>
            <p v-if="getConnectedOntologies(selectedCluster.id).length === 0" class="no-data">
              연결된 온톨로지가 없습니다
            </p>
          </div>
          
          <button @click="goToOntologyDetail(selectedCluster)" class="btn btn-primary btn-full">
            📊 상세 그래프 보기
          </button>
        </div>
      </div>
      
      <!-- 선택된 연결선 정보 패널 -->
      <div v-if="selectedWorldLink && !selectedCluster" class="world-link-panel">
        <div class="panel-header">
          <div class="link-icon">🔗</div>
          <div class="header-info">
            <h3>온톨로지 연결</h3>
            <span class="link-type">{{ getRelationTypeLabel(selectedWorldLink.relation_type) }}</span>
          </div>
          <button @click="selectedWorldLink = null" class="close-btn">&times;</button>
        </div>
        <div class="panel-content">
          <div class="link-connection">
            <div class="link-node" :style="{ borderColor: getNodeColor(selectedWorldLink.source_ontology_id) }">
              {{ getClusterName(selectedWorldLink.source_ontology_id) }}
            </div>
            <div class="link-arrow" :style="{ color: getSimilarityColor(selectedWorldLink.similarity) }">
              ↔
            </div>
            <div class="link-node" :style="{ borderColor: getNodeColor(selectedWorldLink.target_ontology_id) }">
              {{ getClusterName(selectedWorldLink.target_ontology_id) }}
            </div>
          </div>
          
          <div class="similarity-bar">
            <label>유사도</label>
            <div class="bar-container">
              <div class="bar-fill" :style="{ 
                width: (selectedWorldLink.similarity * 100) + '%',
                background: getSimilarityColor(selectedWorldLink.similarity)
              }"></div>
            </div>
            <span class="similarity-value">{{ Math.round(selectedWorldLink.similarity * 100) }}%</span>
          </div>
          
          <p v-if="selectedWorldLink.description" class="link-description">
            {{ selectedWorldLink.description }}
          </p>
        </div>
      </div>
      
      <!-- 범례 -->
      <div class="world-legend">
        <h4>📊 범례</h4>
        <div class="legend-items">
          <div class="legend-item">
            <div class="legend-color" style="background: linear-gradient(90deg, #667eea, #764ba2);"></div>
            <span>연결선 (유사도)</span>
          </div>
          <div class="legend-item">
            <div class="legend-color" style="background: #27ae60;"></div>
            <span>높은 유사도 (70%+)</span>
          </div>
          <div class="legend-item">
            <div class="legend-color" style="background: #f39c12;"></div>
            <span>중간 유사도 (40-70%)</span>
          </div>
          <div class="legend-item">
            <div class="legend-color" style="background: #95a5a6;"></div>
            <span>낮은 유사도 (~40%)</span>
          </div>
        </div>
        <p class="legend-hint">클러스터 클릭: 정보 보기 | 더블클릭: 상세 이동</p>
      </div>
    </div>

  </div>
</template>

<script>
import { compassAPI, ontologyAPI, categoryAPI } from '../services/api'
import * as d3Force from 'd3-force'

export default {
  name: 'Compass',
  data() {
    return {
      viewMode: 'graph',
      loading: false,
      ontologies: [],
      categories: [],
      selectedOntologyId: '',
      graphData: { nodes: [], links: [] },
      relationTypes: [],
      nodePositions: {},
      canvasWidth: 1600,
      canvasHeight: 1000,
      selectedNode: null,
      hoverNode: null,
      highlightedNode: null,
      generatingEdges: false,
      tracing: false,
      insightResult: null,
      edgeIdMap: {},
      simulation: null,
      
      // 줌/팬
      zoom: 1,
      panX: 0,
      panY: 0,
      isPanning: false,
      panStartX: 0,
      panStartY: 0,
      
      // 월드맵
      worldMapData: { clusters: [], links: [] },
      clusterPositions: {},
      selectedCluster: null,
      selectedWorldLink: null,
      analyzingRelations: false,
      
      
      // 노드 드래그
      draggingNode: null,
      dragStartPos: null,
      dragOffset: { x: 0, y: 0 },
      
      // 노드 연결
      isConnecting: false,
      connectingFrom: null,
      connectingLine: null,
      showEdgeModal: false,
      pendingEdge: null,
      
      // 노드 수정/삭제
      showEditModal: false,
      showDeleteConfirm: false,
      editForm: {
        name: '',
        description: ''
      },
      
      // 엣지(연결선) 관련
      selectedEdge: null,
      showEdgeEditModal: false,
      showEdgeDeleteConfirm: false,
      edgeEditForm: {
        relationType: '',
        description: ''
      }
    }
  },
  computed: {
    currentOntologyName() {
      if (!this.selectedOntologyId) return '전체 온톨로지'
      const ont = this.ontologies.find(o => o.id === parseInt(this.selectedOntologyId))
      return ont ? ont.name : '온톨로지'
    },
  },
  mounted() {
    this.loadOntologies()
    this.loadRelationTypes()
    // 캔버스 크기 먼저 설정 후 데이터 로드
    this.$nextTick(() => {
      this.updateCanvasSize()
      this.loadGraphData()
    })
    window.addEventListener('resize', this.updateCanvasSize)
    window.addEventListener('mousemove', this.onGlobalMouseMove)
    window.addEventListener('mouseup', this.onGlobalMouseUp)
    window.addEventListener('keydown', this.onKeyDown)
  },
  beforeUnmount() {
    window.removeEventListener('resize', this.updateCanvasSize)
    window.removeEventListener('mousemove', this.onGlobalMouseMove)
    window.removeEventListener('mouseup', this.onGlobalMouseUp)
    window.removeEventListener('keydown', this.onKeyDown)
    if (this.simulation) {
      this.simulation.stop()
    }
  },
  methods: {
    async loadOntologies() {
      try {
        const response = await ontologyAPI.getAll()
        this.ontologies = response.data
      } catch (error) {
        console.error('온톨로지 로딩 실패:', error)
      }
    },
    async loadRelationTypes() {
      try {
        const response = await compassAPI.getRelationTypes()
        this.relationTypes = response.data.relation_types
      } catch (error) {
        this.relationTypes = [
          { value: 'causes', label: '원인이 됨' },
          { value: 'leads_to', label: '이어짐' },
          { value: 'relates_to', label: '관련됨' }
        ]
      }
    },
    async loadGraphData() {
      this.loading = true
      try {
        const graphResponse = await compassAPI.getGraph(this.selectedOntologyId || null)
        this.graphData = graphResponse.data
        
        if (this.selectedOntologyId) {
          const catResponse = await categoryAPI.getByOntology(this.selectedOntologyId)
          this.categories = catResponse.data
        } else {
          const catResponse = await categoryAPI.getAll()
          this.categories = catResponse.data
        }
        
        const edgesResponse = await compassAPI.getEdges(this.selectedOntologyId || null)
        this.edgeIdMap = {}
        for (const edge of edgesResponse.data) {
          this.edgeIdMap[`${edge.source_category_id}-${edge.target_category_id}`] = edge.id
        }
        
        this.runForceSimulation()
      } catch (error) {
        console.error('그래프 로딩 실패:', error)
      } finally {
        this.loading = false
      }
    },
    
    runForceSimulation() {
      const nodes = this.graphData.nodes
      const links = this.graphData.links
      
      if (nodes.length === 0) {
        this.nodePositions = {}
        return
      }
      
      const centerX = this.canvasWidth / 2
      const centerY = this.canvasHeight / 2
      const width = this.canvasWidth
      const height = this.canvasHeight
      
      // 노드 수에 따라 파라미터 조절
      const nodeCount = nodes.length
      const spreadFactor = Math.min(1, 50 / nodeCount) // 노드가 많을수록 더 퍼뜨림
      
      // 노드 데이터 준비 - 원형으로 초기 배치
      const simNodes = nodes.map((n, i) => {
        const angle = (2 * Math.PI * i) / nodes.length
        const radius = Math.min(width, height) * 0.4
        return {
          id: n.id,
          x: centerX + radius * Math.cos(angle),
          y: centerY + radius * Math.sin(angle)
        }
      })
      
      // 링크 데이터 준비 - ID로 참조
      const nodeMap = {}
      simNodes.forEach(n => nodeMap[n.id] = n)
      
      const simLinks = links.map(l => ({
        source: l.source,
        target: l.target
      })).filter(l => nodeMap[l.source] && nodeMap[l.target])
      
      // 기존 시뮬레이션 정지
      if (this.simulation) {
        this.simulation.stop()
      }
      
      // 노드 수에 따라 반발력 조절 - 더 강하게
      const repelStrength = -1500 - (nodeCount * 20)
      const collisionRadius = Math.max(30, 60 - nodeCount * 0.2)
      const linkDistance = Math.max(100, 200 - nodeCount * 0.5)
      
      // D3 Force Simulation 생성
      this.simulation = d3Force.forceSimulation(simNodes)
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
      
      // 시뮬레이션 실행 (동기적으로)
      for (let i = 0; i < 500; i++) {
        this.simulation.tick()
      }
      this.simulation.stop()
      
      // 최종 위치 설정
      const newPositions = {}
      const margin = 80
      
      simNodes.forEach(node => {
        // 경계 내로 제한
        let x = Math.max(margin, Math.min(width - margin, node.x))
        let y = Math.max(margin, Math.min(height - margin, node.y))
        
        // 중앙 영역 회피 (온톨로지 이름 영역)
        const dx = x - centerX
        const dy = y - centerY
        const dist = Math.sqrt(dx * dx + dy * dy)
        const minDist = 100
        
        if (dist < minDist && dist > 0) {
          const pushFactor = minDist / dist
          x = centerX + dx * pushFactor
          y = centerY + dy * pushFactor
        }
        
        newPositions[node.id] = { x, y }
      })
      
      this.nodePositions = newPositions
      
      // 강제 업데이트
      this.$forceUpdate()
    },
    
    updateCanvasSize() {
      const container = this.$refs.graphContainer || this.$refs.worldContainer
      if (container) {
        // 컨테이너 크기 기반으로 캔버스 설정
        const rect = container.getBoundingClientRect()
        this.canvasWidth = Math.max(1400, rect.width || 1400)
        this.canvasHeight = Math.max(900, rect.height || 900)
        this.calculateClusterPositions()
      }
    },
    
    getNodePosition(nodeId) {
      const pos = this.nodePositions[nodeId]
      if (pos && pos.x !== undefined && pos.y !== undefined) {
        return pos
      }
      // 폴백: 원형 배치
      const nodes = this.graphData.nodes
      const index = nodes.findIndex(n => n.id === nodeId)
      if (index >= 0) {
        const angle = (2 * Math.PI * index) / nodes.length
        const radius = Math.min(this.canvasWidth, this.canvasHeight) * 0.35
        return {
          x: this.canvasWidth / 2 + radius * Math.cos(angle),
          y: this.canvasHeight / 2 + radius * Math.sin(angle)
        }
      }
      return { x: this.canvasWidth / 2, y: this.canvasHeight / 2 }
    },
    
    getNodeRadius(node) {
      const baseSize = node.size || 20
      const isHovered = this.hoverNode === node.id
      return isHovered ? baseSize * 1.3 : baseSize
    },
    
    getNodeColor(groupId) {
      const colors = [
        '#667eea', '#764ba2', '#f093fb', '#f5576c', 
        '#4facfe', '#00f2fe', '#43e97b', '#38f9d7',
        '#fa709a', '#fee140', '#30cfd0', '#c43a30'
      ]
      return colors[(groupId - 1) % colors.length]
    },
    
    getRelationColor(relation) {
      const colors = {
        'causes': '#e74c3c',
        'leads_to': '#3498db',
        'relates_to': '#95a5a6',
        'prevents': '#27ae60',
        'same_as': '#9b59b6'
      }
      return colors[relation] || '#95a5a6'
    },
    
    getRelationLabel(relation) {
      const found = this.relationTypes.find(r => r.value === relation)
      return found ? found.label.split(' (')[0] : relation
    },
    
    truncateLabel(label, maxLen) {
      if (!label) return ''
      return label.length > maxLen ? label.substring(0, maxLen) + '...' : label
    },
    
    // 줌/팬
    handleWheel(e) {
      const delta = e.deltaY > 0 ? -0.1 : 0.1
      this.zoom = Math.max(0.2, Math.min(3, this.zoom + delta))
    },
    zoomIn() {
      this.zoom = Math.min(3, this.zoom + 0.2)
    },
    zoomOut() {
      this.zoom = Math.max(0.2, this.zoom - 0.2)
    },
    resetZoom() {
      this.zoom = 1
      this.panX = 0
      this.panY = 0
    },
    startPan(e) {
      if (e.target.closest('.node-group')) return
      this.isPanning = true
      this.panStartX = e.clientX - this.panX
      this.panStartY = e.clientY - this.panY
    },
    doPan(e) {
      if (!this.isPanning) return
      this.panX = e.clientX - this.panStartX
      this.panY = e.clientY - this.panStartY
    },
    endPan() {
      this.isPanning = false
    },
    
    selectNode(node) {
      // 싱글 클릭: 노드 하이라이트만 (패널 열지 않음)
      if (!this.draggingNode && !this.isConnecting) {
        this.selectedEdge = null  // 엣지 패널 닫기
        // 노드 하이라이트만 (시각적 피드백)
        this.highlightedNode = node.id
      }
    },
    
    openNodeDetail(node) {
      // 더블 클릭: 노드 상세 패널 열기
      this.selectedNode = node
      this.selectedEdge = null
      this.insightResult = null
      this.highlightedNode = null
    },
    
    // 노드 드래그 기능
    startNodeDrag(e, node) {
      // 연결 모드에서 노드 클릭 시 연결 완료
      if (this.isConnecting) {
        this.finishConnecting(node)
        return
      }
      
      e.preventDefault()
      
      // 드래그 시작 위치 기록
      this.dragStartPos = { x: e.clientX, y: e.clientY }
      this.draggingNode = node.id
      
      const container = this.$refs.graphContainer
      const rect = container.getBoundingClientRect()
      const pos = this.getNodePosition(node.id)
      
      // 마우스 위치와 노드 중심의 오프셋 계산
      const mouseX = (e.clientX - rect.left - this.panX) / this.zoom
      const mouseY = (e.clientY - rect.top - this.panY) / this.zoom
      
      this.dragOffset = {
        x: pos.x - mouseX,
        y: pos.y - mouseY
      }
    },
    
    onGlobalMouseMove(e) {
      // 노드 드래그 중
      if (this.draggingNode) {
        const container = this.$refs.graphContainer
        if (!container) return
        
        const rect = container.getBoundingClientRect()
        const mouseX = (e.clientX - rect.left - this.panX) / this.zoom
        const mouseY = (e.clientY - rect.top - this.panY) / this.zoom
        
        const newX = mouseX + this.dragOffset.x
        const newY = mouseY + this.dragOffset.y
        
        // 위치 업데이트
        this.nodePositions = {
          ...this.nodePositions,
          [this.draggingNode]: { x: newX, y: newY }
        }
      }
      
      // 연결 라인 드래그 중
      if (this.isConnecting && this.connectingFrom !== null) {
        const container = this.$refs.graphContainer
        if (!container) return
        
        const rect = container.getBoundingClientRect()
        const mouseX = (e.clientX - rect.left - this.panX) / this.zoom
        const mouseY = (e.clientY - rect.top - this.panY) / this.zoom
        
        const sourcePos = this.getNodePosition(this.connectingFrom)
        
        this.connectingLine = {
          x1: sourcePos.x,
          y1: sourcePos.y,
          x2: mouseX,
          y2: mouseY
        }
      }
    },
    
    onGlobalMouseUp(e) {
      if (this.draggingNode) {
        // 클릭인지 드래그인지 확인 (5px 이상 이동하면 드래그)
        const moved = this.dragStartPos && 
          (Math.abs(e.clientX - this.dragStartPos.x) > 5 || 
           Math.abs(e.clientY - this.dragStartPos.y) > 5)
        
        if (!moved) {
          // 클릭이면 노드 선택
          const node = this.graphData.nodes.find(n => n.id === this.draggingNode)
          if (node) {
            this.selectNode(node)
          }
        }
        
        this.draggingNode = null
        this.dragOffset = { x: 0, y: 0 }
        this.dragStartPos = null
      }
    },
    
    onKeyDown(e) {
      if (e.key === 'Escape') {
        this.cancelConnecting()
        this.cancelEdgeCreation()
        this.closeEditModal()
        this.showDeleteConfirm = false
        this.showEdgeDeleteConfirm = false
        this.closeEdgeEditModal()
        this.selectedNode = null
        this.selectedEdge = null
        this.highlightedNode = null
      }
    },
    
    // 패널에서 연결 시작
    startConnectFromPanel() {
      if (!this.selectedNode) return
      this.startConnectFromNode(null, this.selectedNode)
    },
    
    // 노드에서 연결 시작 (+ 버튼 클릭)
    startConnectFromNode(e, node) {
      if (e) {
        e.preventDefault()
        e.stopPropagation()
      }
      
      this.isConnecting = true
      this.connectingFrom = node.id
      this.selectedNode = null  // 패널 닫기
      
      const pos = this.getNodePosition(node.id)
      this.connectingLine = {
        x1: pos.x,
        y1: pos.y,
        x2: pos.x,
        y2: pos.y
      }
    },
    
    // 노드 연결 기능 (기존 호환)
    startConnecting(e, node) {
      this.startConnectFromNode(e, node)
    },
    
    finishConnecting(targetNode) {
      if (!this.isConnecting || this.connectingFrom === null) return
      if (this.connectingFrom === targetNode.id) {
        this.cancelConnecting()
        return
      }
      
      // 이미 연결이 있는지 확인
      const existingLink = this.graphData.links.find(l => 
        (l.source === this.connectingFrom && l.target === targetNode.id) ||
        (l.source === targetNode.id && l.target === this.connectingFrom)
      )
      
      if (existingLink) {
        alert('이미 연결이 존재합니다.')
        this.cancelConnecting()
        return
      }
      
      // 관계 선택 모달 표시
      this.pendingEdge = {
        source: this.connectingFrom,
        target: targetNode.id
      }
      this.showEdgeModal = true
      this.isConnecting = false
      this.connectingLine = null
    },
    
    cancelConnecting() {
      this.isConnecting = false
      this.connectingFrom = null
      this.connectingLine = null
    },
    
    async createEdgeWithType(relationType) {
      if (!this.pendingEdge) return
      
      try {
        await compassAPI.createEdge({
          source_category_id: this.pendingEdge.source,
          target_category_id: this.pendingEdge.target,
          relation_type: relationType,
          weight: 1.0,
          description: ''
        })
        
        await this.loadGraphData()
        this.cancelEdgeCreation()
      } catch (error) {
        console.error('연결 생성 실패:', error)
        alert('연결 생성에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      }
    },
    
    cancelEdgeCreation() {
      this.showEdgeModal = false
      this.pendingEdge = null
      this.cancelConnecting()
    },
    
    // 엣지(연결선) 관련 메서드
    selectEdge(link) {
      this.selectedEdge = link
      this.selectedNode = null  // 노드 패널 닫기
      this.highlightedNode = null  // 노드 하이라이트 해제
    },
    
    openEdgeEditModal() {
      if (!this.selectedEdge) return
      
      this.edgeEditForm = {
        relationType: this.selectedEdge.label,
        description: ''
      }
      this.showEdgeEditModal = true
    },
    
    closeEdgeEditModal() {
      this.showEdgeEditModal = false
      this.edgeEditForm = { relationType: '', description: '' }
    },
    
    async saveEdgeEdit() {
      if (!this.selectedEdge || !this.edgeEditForm.relationType) {
        alert('관계 유형을 선택해주세요.')
        return
      }
      
      try {
        // 엣지 ID 찾기
        const edgeKey = `${this.selectedEdge.source}-${this.selectedEdge.target}`
        const edgeId = this.edgeIdMap[edgeKey]
        
        if (!edgeId) {
          alert('엣지를 찾을 수 없습니다.')
          return
        }
        
        await compassAPI.updateEdge(edgeId, {
          relation_type: this.edgeEditForm.relationType,
          weight: 1.0,
          description: ''
        })
        
        // 로컬 데이터 업데이트
        const link = this.graphData.links.find(l => 
          l.source === this.selectedEdge.source && l.target === this.selectedEdge.target
        )
        if (link) {
          link.label = this.edgeEditForm.relationType
          this.selectedEdge = { ...link }
        }
        
        this.closeEdgeEditModal()
      } catch (error) {
        console.error('연결 수정 실패:', error)
        alert('연결 수정에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      }
    },
    
    confirmDeleteEdge() {
      this.showEdgeDeleteConfirm = true
    },
    
    async deleteEdge() {
      if (!this.selectedEdge) return
      
      try {
        const edgeKey = `${this.selectedEdge.source}-${this.selectedEdge.target}`
        const edgeId = this.edgeIdMap[edgeKey]
        
        if (!edgeId) {
          alert('엣지를 찾을 수 없습니다.')
          return
        }
        
        await compassAPI.deleteEdge(edgeId)
        
        this.showEdgeDeleteConfirm = false
        this.selectedEdge = null
        
        await this.loadGraphData()
      } catch (error) {
        console.error('연결 삭제 실패:', error)
        alert('연결 삭제에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      }
    },
    
    jumpToNodeById(nodeId) {
      const node = this.graphData.nodes.find(n => n.id === nodeId)
      if (node) {
        this.selectedEdge = null
        this.jumpToNode(node)
      }
    },
    
    onNodeMouseEnter(node) {
      if (!this.draggingNode) {
        this.hoverNode = node.id
      }
    },
    
    onNodeMouseLeave(node) {
      if (!this.draggingNode) {
        this.hoverNode = null
      }
    },
    
    getNodeStroke(node) {
      if (this.selectedNode && this.selectedNode.id === node.id) return '#333'
      if (this.isConnecting && this.connectingFrom !== node.id) return '#667eea'
      return 'white'
    },
    
    getNodeStrokeWidth(node) {
      if (this.selectedNode && this.selectedNode.id === node.id) return 3
      if (this.isConnecting && this.connectingFrom !== node.id) return 2
      return 1.5
    },
    
    getNodeName(nodeId) {
      const node = this.graphData.nodes.find(n => n.id === nodeId)
      return node ? node.label : nodeId
    },
    
    // 연결된 노드 가져오기
    getConnectedNodes(nodeId) {
      const connected = []
      
      this.graphData.links.forEach(link => {
        if (link.source === nodeId) {
          const targetNode = this.graphData.nodes.find(n => n.id === link.target)
          if (targetNode) {
            connected.push({
              id: link.target,
              node: targetNode,
              direction: '→',
              type: link.label
            })
          }
        } else if (link.target === nodeId) {
          const sourceNode = this.graphData.nodes.find(n => n.id === link.source)
          if (sourceNode) {
            connected.push({
              id: link.source,
              node: sourceNode,
              direction: '←',
              type: link.label
            })
          }
        }
      })
      
      return connected
    },
    
    // 노드로 이동
    jumpToNode(node) {
      this.selectedNode = node
      this.insightResult = null
      
      // 해당 노드로 뷰 이동
      const pos = this.getNodePosition(node.id)
      this.panX = this.canvasWidth / 2 - pos.x * this.zoom
      this.panY = this.canvasHeight / 2 - pos.y * this.zoom
    },
    
    // 수정 모달
    openEditModal() {
      if (!this.selectedNode) return
      
      this.editForm = {
        name: this.selectedNode.label,
        description: this.selectedNode.description || ''
      }
      this.showEditModal = true
    },
    
    closeEditModal() {
      this.showEditModal = false
      this.editForm = { name: '', description: '' }
    },
    
    async saveNodeEdit() {
      if (!this.selectedNode || !this.editForm.name.trim()) {
        alert('이름을 입력해주세요.')
        return
      }
      
      try {
        await categoryAPI.update(this.selectedNode.id, {
          name: this.editForm.name.trim(),
          description: this.editForm.description.trim()
        })
        
        // 로컬 데이터 업데이트
        const node = this.graphData.nodes.find(n => n.id === this.selectedNode.id)
        if (node) {
          node.label = this.editForm.name.trim()
          node.description = this.editForm.description.trim()
          this.selectedNode = { ...node }
        }
        
        this.closeEditModal()
      } catch (error) {
        console.error('수정 실패:', error)
        alert('수정에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      }
    },
    
    // 삭제 확인
    confirmDeleteNode() {
      this.showDeleteConfirm = true
    },
    
    async deleteNode() {
      if (!this.selectedNode) return
      
      try {
        await categoryAPI.delete(this.selectedNode.id)
        
        this.showDeleteConfirm = false
        this.selectedNode = null
        
        // 그래프 다시 로드
        await this.loadGraphData()
      } catch (error) {
        console.error('삭제 실패:', error)
        alert('삭제에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      }
    },
    
    async traceInsight() {
      if (!this.selectedNode) return
      this.tracing = true
      try {
        const response = await compassAPI.traceInsight(
          this.selectedNode.id,
          this.selectedOntologyId || null
        )
        this.insightResult = response.data
      } catch (error) {
        console.error('인사이트 추적 실패:', error)
      } finally {
        this.tracing = false
      }
    },
    
    async autoGenerateEdges() {
      if (!this.selectedOntologyId) return
      if (!confirm('AI가 관계를 자동 생성합니다. 계속하시겠습니까?')) return
      
      this.generatingEdges = true
      try {
        const response = await compassAPI.autoGenerateEdges(this.selectedOntologyId)
        await this.loadGraphData()
        alert(response.data.message)
      } catch (error) {
        console.error('자동 관계 생성 실패:', error)
        alert('자동 관계 생성에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.generatingEdges = false
      }
    },
    
    // 월드맵
    async switchToWorldMap() {
      this.viewMode = 'world'
      await this.loadWorldMap()
    },
    async loadWorldMap() {
      try {
        const response = await compassAPI.getWorldMap()
        this.worldMapData = response.data
        this.calculateClusterPositions()
      } catch (error) {
        console.error('월드맵 로딩 실패:', error)
      }
    },
    calculateClusterPositions() {
      const clusters = this.worldMapData.clusters
      const centerX = this.canvasWidth / 2
      const centerY = this.canvasHeight / 2
      const radius = Math.min(this.canvasWidth, this.canvasHeight) / 3
      
      this.clusterPositions = {}
      clusters.forEach((cluster, index) => {
        const angle = (2 * Math.PI * index) / clusters.length - Math.PI / 2
        this.clusterPositions[cluster.id] = {
          x: centerX + radius * Math.cos(angle),
          y: centerY + radius * Math.sin(angle)
        }
      })
    },
    getClusterPosition(clusterId) {
      return this.clusterPositions[clusterId] || { x: this.canvasWidth / 2, y: this.canvasHeight / 2 }
    },
    
    selectCluster(cluster) {
      this.selectedCluster = cluster
      this.selectedWorldLink = null
    },
    
    selectWorldLink(link) {
      this.selectedWorldLink = link
      this.selectedCluster = null
    },
    
    goToOntologyDetail(cluster) {
      this.selectedOntologyId = cluster.id
      this.viewMode = 'graph'
      this.selectedCluster = null
      this.loadGraphData()
    },
    
    jumpToCluster(cluster) {
      this.selectedCluster = cluster
    },
    
    getClusterName(ontologyId) {
      const cluster = this.worldMapData.clusters.find(c => c.id === ontologyId)
      return cluster ? cluster.name : '알 수 없음'
    },
    
    getConnectedOntologies(ontologyId) {
      const connected = []
      for (const link of this.worldMapData.links) {
        if (link.source_ontology_id === ontologyId) {
          const target = this.worldMapData.clusters.find(c => c.id === link.target_ontology_id)
          if (target) {
            connected.push({ ...target, similarity: link.similarity })
          }
        } else if (link.target_ontology_id === ontologyId) {
          const source = this.worldMapData.clusters.find(c => c.id === link.source_ontology_id)
          if (source) {
            connected.push({ ...source, similarity: link.similarity })
          }
        }
      }
      return connected
    },
    
    getSimilarityColor(similarity) {
      if (similarity >= 0.7) return '#27ae60'  // 높음: 초록
      if (similarity >= 0.4) return '#f39c12'  // 중간: 주황
      return '#95a5a6'  // 낮음: 회색
    },
    
    getRelationTypeLabel(type) {
      const labels = {
        'related_to': '관련됨',
        'complements': '보완 관계',
        'overlaps': '중복 영역',
        'depends_on': '의존 관계',
        'independent': '독립적'
      }
      return labels[type] || type
    },
    
    async analyzeRelations() {
      this.analyzingRelations = true
      try {
        const response = await compassAPI.analyzeOntologyRelations()
        alert(response.data.message || '관계 분석이 완료되었습니다.')
        await this.loadWorldMap()
      } catch (error) {
        console.error('관계 분석 실패:', error)
        alert('관계 분석에 실패했습니다: ' + (error.response?.data?.detail || error.message))
      } finally {
        this.analyzingRelations = false
      }
    },
    
  }
}
</script>

<style scoped>
.compass {
  height: calc(100vh - 80px);
  display: flex;
  flex-direction: column;
  padding: 1rem;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  flex-shrink: 0;
}

.header-left h2 {
  font-size: 1.6rem;
  color: #333;
  margin-bottom: 0.25rem;
}

.header-left p {
  color: #666;
  font-size: 0.95rem;
}

.view-toggle {
  display: flex;
  gap: 0.5rem;
}

.toggle-btn {
  padding: 0.6rem 1.2rem;
  border: 2px solid #667eea;
  background: white;
  color: #667eea;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.3s;
}

.toggle-btn.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-color: transparent;
}

.toggle-btn:hover:not(.active) {
  background: #f0f0ff;
}

/* ========== 그래프 뷰 ========== */
.graph-view {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
}

.graph-controls {
  display: flex;
  gap: 1rem;
  align-items: center;
  padding: 1rem;
  background: white;
  border-radius: 10px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1);
  margin-bottom: 1rem;
}

.form-select {
  padding: 0.5rem 1rem;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 0.95rem;
  min-width: 200px;
}

.zoom-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.25rem 0.75rem;
  background: #f0f0f0;
  border-radius: 20px;
}

.zoom-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: white;
  border-radius: 50%;
  cursor: pointer;
  font-size: 0.9rem;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.zoom-btn:hover {
  background: #667eea;
  color: white;
}

.zoom-level {
  font-size: 0.85rem;
  color: #666;
  min-width: 45px;
  text-align: center;
}

.btn {
  padding: 0.6rem 1.2rem;
  border: none;
  border-radius: 6px;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-ai {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
  margin-left: auto;
}

.btn-ai:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(240, 147, 251, 0.4);
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinning {
  display: inline-block;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.graph-container {
  flex: 1;
  background: linear-gradient(135deg, #f8f9ff 0%, #fff 50%, #f0f4ff 100%);
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1);
  overflow: hidden;
  position: relative;
  cursor: grab;
  min-height: 600px;
}

.graph-container:active {
  cursor: grabbing;
}

.graph-svg {
  width: 100%;
  height: 100%;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255,255,255,0.9);
  z-index: 10;
}

.loading-spinner {
  width: 50px;
  height: 50px;
  border: 4px solid #f3f3f3;
  border-top: 4px solid #667eea;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 1rem;
}

/* 중앙 온톨로지 이름 */
.center-ontology {
  pointer-events: none;
}

.center-glow {
  animation: pulse 4s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.2; }
  50% { opacity: 0.4; }
}

.center-circle {
  filter: drop-shadow(0 2px 8px rgba(102, 126, 234, 0.2));
}

.center-title {
  fill: #333;
  font-size: 15px;
  font-weight: 700;
}

.center-count {
  fill: #888;
  font-size: 11px;
}

/* 노드 & 링크 */
.node-group {
  cursor: grab;
}

.node-group:active {
  cursor: grabbing;
}

.node-group.dragging {
  cursor: grabbing;
}

.node-group.dragging .node-circle {
  filter: drop-shadow(0 8px 20px rgba(0,0,0,0.3));
}

.node-group.connect-target .node-circle {
  stroke: #667eea;
  stroke-width: 3px;
  animation: pulse-border 1s ease-in-out infinite;
}

@keyframes pulse-border {
  0%, 100% { stroke-opacity: 1; }
  50% { stroke-opacity: 0.5; }
}

.node-circle {
  transition: r 0.2s ease-out, stroke-width 0.2s, filter 0.2s;
  filter: drop-shadow(0 2px 4px rgba(0,0,0,0.15));
}

.node-label {
  fill: white;
  font-weight: 600;
  pointer-events: none;
  text-shadow: 0 1px 2px rgba(0,0,0,0.5);
  transition: font-size 0.2s;
}

/* 노드 하이라이트 (싱글 클릭) */
.node-group.highlighted .node-circle {
  stroke: #ffd700;
  stroke-width: 4px;
  filter: drop-shadow(0 0 10px rgba(255, 215, 0, 0.6));
}

/* 노드 선택됨 (더블 클릭, 패널 열림) */
.node-group.selected .node-circle {
  stroke: #667eea;
  stroke-width: 4px;
  filter: drop-shadow(0 0 15px rgba(102, 126, 234, 0.7));
}

/* 연결 버튼 */
.connect-button {
  cursor: pointer;
  transition: all 0.2s;
}

.connect-button circle {
  filter: drop-shadow(0 2px 6px rgba(102, 126, 234, 0.4));
  transition: all 0.2s;
}

.connect-button:hover circle {
  fill: #5a6fd6;
  filter: drop-shadow(0 4px 12px rgba(102, 126, 234, 0.6));
  transform: scale(1.1);
}

.connect-button text {
  user-select: none;
}

/* 연결 중인 라인 */
.connecting-line {
  pointer-events: none;
  animation: dash-move 0.5s linear infinite;
}

@keyframes dash-move {
  0% { stroke-dashoffset: 0; }
  100% { stroke-dashoffset: 12; }
}

/* 링크(연결선) 스타일 */
.link-group {
  cursor: pointer;
  pointer-events: all;
}

.link-hitarea {
  cursor: pointer;
  pointer-events: stroke !important;
}

.link-hitarea:hover {
  stroke: rgba(100,126,234,0.15) !important;
}

.link-group:hover .link-line {
  stroke-opacity: 0.8 !important;
  stroke-width: 3px !important;
  filter: drop-shadow(0 0 4px currentColor);
}

.link-group.selected .link-line {
  stroke-opacity: 0.9;
  stroke-width: 3px;
}

.link-line {
  pointer-events: none;
  transition: stroke-width 0.2s, stroke-opacity 0.2s;
}

.link-label-visible {
  font-size: 11px;
  font-weight: 600;
  pointer-events: none;
  text-shadow: 0 1px 3px rgba(255,255,255,0.8);
}

/* 엣지 상세 패널 */
.edge-detail-panel {
  position: absolute;
  top: 1rem;
  right: 1rem;
  width: 340px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0,0,0,0.15);
  z-index: 20;
  animation: slide-in 0.3s ease-out;
}

.edge-detail-panel .panel-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem;
  border-bottom: 1px solid #eee;
}

.edge-icon {
  width: 45px;
  height: 45px;
  border-radius: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.3rem;
}

.edge-type {
  font-size: 0.85rem;
  font-weight: 600;
}

.edge-detail-panel .panel-content {
  padding: 1.25rem;
}

.edge-connection {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 10px;
  margin-bottom: 1.25rem;
}

.edge-node {
  padding: 0.5rem 1rem;
  background: white;
  border-radius: 8px;
  border: 1px solid #ddd;
  cursor: pointer;
  transition: all 0.2s;
}

.edge-node:hover {
  background: #667eea;
  border-color: #667eea;
}

.edge-node:hover .node-label {
  color: white;
}

.edge-node .node-label {
  font-size: 0.9rem;
  font-weight: 500;
  color: #333;
  transition: color 0.2s;
}

.edge-arrow {
  font-size: 1.5rem;
  font-weight: bold;
}

.relation-badge {
  display: inline-block;
  padding: 0.5rem 1rem;
  border-radius: 20px;
  color: white;
  font-size: 0.9rem;
  font-weight: 500;
}

/* 관계 유형 선택 */
.relation-select {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.relation-option {
  padding: 0.75rem 1rem;
  border: 2px solid #ddd;
  border-radius: 8px;
  background: white;
  cursor: pointer;
  font-size: 0.95rem;
  text-align: left;
  transition: all 0.2s;
}

.relation-option:hover {
  border-color: #667eea;
}

.relation-option.active {
  font-weight: 600;
}

.edge-preview {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 10px;
  margin-bottom: 1.25rem;
  font-weight: 500;
}

.edge-preview .arrow {
  color: #667eea;
  font-size: 1.2rem;
}

/* 모드 인디케이터 */
.mode-indicator {
  position: absolute;
  bottom: 1rem;
  left: 50%;
  transform: translateX(-50%);
  padding: 0.75rem 1.5rem;
  border-radius: 30px;
  font-weight: 500;
  font-size: 0.9rem;
  z-index: 100;
  animation: slide-up 0.3s ease-out;
}

@keyframes slide-up {
  from { 
    opacity: 0;
    transform: translateX(-50%) translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateX(-50%) translateY(0);
  }
}

.mode-indicator.connecting {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.mode-indicator.dragging {
  background: #333;
  color: white;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
}

/* 연결 관계 선택 모달 */
.edge-modal-overlay {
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
  animation: fade-in 0.2s ease-out;
}

@keyframes fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

.edge-modal {
  background: white;
  padding: 2rem;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  min-width: 400px;
  max-width: 500px;
  animation: modal-pop 0.3s ease-out;
}

@keyframes modal-pop {
  from {
    opacity: 0;
    transform: scale(0.9);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.edge-modal h3 {
  margin: 0 0 1rem 0;
  font-size: 1.3rem;
  color: #333;
}

.edge-info {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
  padding: 1rem;
  background: #f8f9ff;
  border-radius: 10px;
}

.from-node, .to-node {
  padding: 0.5rem 1rem;
  background: #667eea;
  color: white;
  border-radius: 20px;
  font-weight: 500;
}

.arrow {
  font-size: 1.5rem;
  color: #667eea;
}

.relation-options {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.75rem;
  margin-bottom: 1.5rem;
}

.relation-btn {
  padding: 0.75rem 1rem;
  border: 2px solid #ddd;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: all 0.2s;
}

.relation-btn:hover {
  background: #f0f0ff;
  border-color: #667eea;
  transform: translateY(-2px);
}

.cancel-btn {
  width: 100%;
  padding: 0.75rem;
  border: none;
  background: #f0f0f0;
  color: #666;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.95rem;
  transition: all 0.2s;
}

.cancel-btn:hover {
  background: #e0e0e0;
}

/* 노드 상세 패널 */
.node-detail-panel {
  position: absolute;
  top: 1rem;
  right: 1rem;
  width: 360px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0,0,0,0.15);
  z-index: 20;
  animation: slide-in 0.3s ease-out;
}

@keyframes slide-in {
  from {
    opacity: 0;
    transform: translateX(20px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.node-detail-panel .panel-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem;
  border-bottom: 1px solid #eee;
}

.node-badge {
  width: 45px;
  height: 45px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: 700;
  font-size: 1rem;
}

.header-info {
  flex: 1;
}

.header-info h3 {
  margin: 0 0 0.25rem 0;
  font-size: 1.15rem;
  color: #333;
}

.node-id {
  font-size: 0.8rem;
  color: #999;
}

.node-detail-panel .panel-content {
  padding: 1.25rem;
}

.info-section {
  margin-bottom: 1.25rem;
}

.info-section label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  color: #666;
  margin-bottom: 0.5rem;
}

.description {
  margin: 0;
  font-size: 0.95rem;
  color: #333;
  line-height: 1.5;
}

.no-data {
  margin: 0;
  font-size: 0.9rem;
  color: #999;
  font-style: italic;
}

.connected-list {
  max-height: 150px;
  overflow-y: auto;
}

.connected-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  background: #f8f9fa;
  border-radius: 6px;
  margin-bottom: 0.5rem;
  cursor: pointer;
  transition: all 0.2s;
}

.connected-item:hover {
  background: #e9ecef;
}

.conn-direction {
  font-size: 1rem;
  color: #667eea;
}

.conn-name {
  flex: 1;
  font-size: 0.9rem;
  color: #333;
}

.conn-type {
  font-size: 0.75rem;
  font-weight: 600;
}

/* 액션 버튼들 */
.action-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.action-btn {
  padding: 0.75rem 1rem;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 0.9rem;
  font-weight: 500;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
}

.action-btn.connect {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.action-btn.insight {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.action-btn.edit {
  background: #f8f9fa;
  color: #333;
  border: 1px solid #ddd;
}

.action-btn.delete {
  background: #fff5f5;
  color: #e74c3c;
  border: 1px solid #ffcccc;
}

.action-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}

.action-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.insight-box {
  margin-top: 1rem;
  padding: 1rem;
  background: #f8f9ff;
  border-radius: 10px;
  border-left: 4px solid #667eea;
}

.insight-box h4 {
  margin: 0 0 0.5rem 0;
  font-size: 0.95rem;
  color: #667eea;
}

.insight-box p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.5;
  color: #333;
}

/* 모달 오버레이 */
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
  animation: fade-in 0.2s ease-out;
}

/* 수정 모달 */
.edit-modal {
  background: white;
  padding: 2rem;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  width: 450px;
  animation: modal-pop 0.3s ease-out;
}

.edit-modal h3 {
  margin: 0 0 1.5rem 0;
  font-size: 1.3rem;
  color: #333;
}

.form-group {
  margin-bottom: 1.25rem;
}

.form-group label {
  display: block;
  font-size: 0.9rem;
  font-weight: 600;
  color: #555;
  margin-bottom: 0.5rem;
}

.form-input {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.form-input:focus {
  outline: none;
  border-color: #667eea;
}

.form-textarea {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  resize: vertical;
  font-family: inherit;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.form-textarea:focus {
  outline: none;
  border-color: #667eea;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  margin-top: 1.5rem;
}

.modal-actions .btn {
  flex: 1;
  padding: 0.85rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.btn-primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.btn-secondary {
  background: #f0f0f0;
  color: #666;
}

.btn-secondary:hover {
  background: #e0e0e0;
}

/* 삭제 모달 */
.delete-modal {
  background: white;
  padding: 2rem;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  width: 400px;
  text-align: center;
  animation: modal-pop 0.3s ease-out;
}

.delete-modal h3 {
  margin: 0 0 1rem 0;
  font-size: 1.3rem;
  color: #e74c3c;
}

.delete-modal p {
  margin: 0 0 0.75rem 0;
  font-size: 1rem;
  color: #333;
}

.delete-modal .warning {
  font-size: 0.85rem;
  color: #999;
}

.btn-danger {
  background: #e74c3c;
  color: white;
}

.btn-danger:hover {
  background: #c0392b;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #999;
}

.panel-content {
  padding: 1.25rem;
}

.btn-trace {
  width: 100%;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  margin-top: 1rem;
}

.insight-box {
  margin-top: 1rem;
  padding: 1rem;
  background: #f8f9ff;
  border-radius: 8px;
  border-left: 4px solid #667eea;
}

.insight-box h4 {
  margin: 0 0 0.5rem 0;
  font-size: 0.95rem;
}

.insight-box p {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.5;
}

/* ========== 월드맵 뷰 ========== */
.world-view {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
}

.world-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.5rem;
  background: white;
  border-radius: 12px;
  margin-bottom: 1rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.08);
}

.world-header .header-title h2 {
  margin: 0;
  font-size: 1.3rem;
}

.world-header .header-title p {
  margin: 0.25rem 0 0 0;
  color: #666;
  font-size: 0.9rem;
}

.btn-analyze {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  padding: 0.75rem 1.5rem;
  border-radius: 10px;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.3s;
}

.btn-analyze:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.btn-analyze:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.world-container {
  flex: 1;
  background: linear-gradient(135deg, #0f0f23 0%, #1a1a3e 50%, #0f0f23 100%);
  border-radius: 16px;
  overflow: hidden;
  box-shadow: inset 0 0 100px rgba(102, 126, 234, 0.1);
}

.world-svg {
  transform-origin: center center;
}

.world-grid line {
  stroke-dasharray: 2, 4;
}

/* 클러스터 연결선 */
.cluster-link-group {
  cursor: pointer;
}

.cluster-link {
  transition: stroke-width 0.3s, stroke-opacity 0.3s;
}

.cluster-link-group:hover .cluster-link {
  stroke-opacity: 1 !important;
  stroke-width: 5px !important;
}

.cluster-link-group.selected .cluster-link {
  stroke-opacity: 1;
}

/* 클러스터 노드 */
.cluster-group {
  cursor: pointer;
  transition: transform 0.3s;
}

.cluster-group:hover {
  filter: url(#clusterGlow);
}

.cluster-group:hover .cluster-glow {
  fill-opacity: 0.3;
}

.cluster-group.selected .cluster-circle {
  stroke: white;
  stroke-width: 4px;
}

.cluster-glow {
  transition: fill-opacity 0.3s;
}

.cluster-circle {
  transition: all 0.3s;
}

.cluster-label {
  fill: white;
  font-size: 15px;
  font-weight: 700;
  text-shadow: 0 2px 8px rgba(0,0,0,0.7);
  pointer-events: none;
}

.cluster-count {
  fill: rgba(255,255,255,0.8);
  font-size: 11px;
  pointer-events: none;
}

.cluster-desc {
  fill: rgba(255,255,255,0.6);
  font-size: 10px;
  font-style: italic;
  pointer-events: none;
}

/* 월드맵 정보 패널 */
.world-info-panel,
.world-link-panel {
  position: absolute;
  top: 5rem;
  right: 1rem;
  width: 320px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0,0,0,0.2);
  z-index: 20;
  animation: slide-in 0.3s ease-out;
}

.world-info-panel .panel-header,
.world-link-panel .panel-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem;
  border-bottom: 1px solid #eee;
}

.cluster-icon,
.link-icon {
  width: 50px;
  height: 50px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
}

.link-icon {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.world-info-panel .panel-content,
.world-link-panel .panel-content {
  padding: 1.25rem;
}

.world-info-panel .description,
.link-description {
  color: #666;
  font-size: 0.9rem;
  line-height: 1.6;
  margin-bottom: 1rem;
  padding: 0.75rem;
  background: #f8f9fa;
  border-radius: 8px;
}

.connected-ontologies h4 {
  font-size: 0.9rem;
  color: #666;
  margin: 0 0 0.75rem 0;
}

.connected-ontologies .connected-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.6rem;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}

.connected-ontologies .connected-item:hover {
  background: #f0f0f0;
}

.conn-color {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.conn-similarity {
  margin-left: auto;
  font-size: 0.85rem;
  font-weight: 600;
  color: #667eea;
}

.btn-full {
  width: 100%;
  margin-top: 1rem;
}

/* 연결 정보 */
.link-connection {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 12px;
  margin-bottom: 1rem;
}

.link-node {
  padding: 0.6rem 1rem;
  background: white;
  border: 2px solid #ddd;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.9rem;
}

.link-arrow {
  font-size: 1.5rem;
  font-weight: bold;
}

.similarity-bar {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
}

.similarity-bar label {
  font-size: 0.85rem;
  color: #666;
  width: 50px;
}

.bar-container {
  flex: 1;
  height: 8px;
  background: #e0e0e0;
  border-radius: 4px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.5s ease;
}

.similarity-value {
  font-weight: 700;
  font-size: 0.95rem;
  width: 45px;
  text-align: right;
}

/* 범례 */
.world-legend {
  position: absolute;
  bottom: 1.5rem;
  left: 1.5rem;
  background: rgba(255,255,255,0.95);
  padding: 1.25rem;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  backdrop-filter: blur(10px);
}

.world-legend h4 {
  margin: 0 0 0.75rem 0;
  font-size: 0.95rem;
}

.legend-items {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  font-size: 0.85rem;
  color: #555;
}

.legend-color {
  width: 20px;
  height: 6px;
  border-radius: 3px;
}

.legend-hint {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid #eee;
  font-size: 0.8rem;
  color: #999;
}

</style>
