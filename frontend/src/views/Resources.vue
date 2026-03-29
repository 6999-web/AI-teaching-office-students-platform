<template>
  <div class="resources-page">
    <!-- 顶层Tab切换：学生作品 vs 我的备课 -->
    <div class="flex border-b border-gray-200 mb-4">
      <button
        class="px-4 py-2 text-sm font-medium border-b-2 transition-colors"
        :class="topTab === 'works' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
        @click="switchTopTab('works')"
      >
        <i class="fas fa-graduation-cap mr-2 text-blue-500"></i>学生作品
      </button>
      <button
        v-if="isTeacher"
        class="px-4 py-2 text-sm font-medium border-b-2 transition-colors"
        :class="topTab === 'teaching' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
        @click="switchTopTab('teaching')"
      >
        <i class="fas fa-book mr-2 text-purple-500"></i>我的备课
      </button>
    </div>

    <!-- 学生作品内容 -->
    <div v-if="topTab === 'works'">
    <!-- 筛选器区 -->
    <div class="ui-card mb-6">
      <div class="flex items-center justify-between">
        <div class="flex items-center space-x-4">
          <div v-if="!isStaff" class="flex items-center space-x-2">
            <button
              type="button"
              class="px-3 py-2 text-sm rounded"
              :class="viewMode === 'approved' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
              @click="setViewMode('approved')"
            >
              已通过资源
            </button>
            <button
              type="button"
              class="px-3 py-2 text-sm rounded"
              :class="viewMode === 'mine' ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
              @click="setViewMode('mine')"
            >
              我的上传
            </button>
          </div>
          <select
            v-if="isStaff"
            v-model="filterClassId"
            @change="handleFilterChange"
            class="px-3 py-2 border border-gray-200 rounded text-sm"
          >
            <option :value="0">全部班级</option>
            <option v-for="c in teacherClasses" :key="c.id" :value="c.id">
              {{ c.course_name }} - {{ c.class_name }}
            </option>
          </select>
          <select
            v-if="isStaff"
            v-model="auditStatus"
            @change="handleFilterChange"
            class="px-3 py-2 border border-gray-200 rounded text-sm"
          >
            <option value="">全部状态</option>
            <option value="PENDING">待审核</option>
            <option value="APPROVED">已通过</option>
            <option value="REJECTED">已驳回</option>
          </select>
          <select v-model="filterCategory" @change="handleFilterChange" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option value="">全部类型</option>
            <option value="NORMAL">一般资源</option>
            <option value="PRACTICE">实践创新</option>
            <option value="INTRO_A">导论A优秀作品</option>
          </select>
          <select v-model="filterTag" @change="handleFilterChange" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option value="">全部标签</option>
            <option v-for="tag in availableTags" :key="tag" :value="tag">{{ tag }}</option>
          </select>
          <div class="relative">
            <input
              v-model="searchKeyword"
              @input="handleSearch"
              type="text"
              placeholder="搜索项目名称..."
              class="px-3 py-2 border border-gray-200 rounded text-sm w-64 pr-8"
            >
            <i class="fas fa-search absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm"></i>
          </div>
          <div v-if="isAdmin" class="relative">
            <input
              v-model="teacherKeyword"
              @input="handleSearch"
              type="text"
              placeholder="搜索教师姓名/工号..."
              class="px-3 py-2 border border-gray-200 rounded text-sm w-56 pr-8"
            >
            <i class="fas fa-user absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm"></i>
          </div>
          <button @click="loadResources" class="px-3 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded">
            <i class="fas fa-filter mr-1"></i>筛选
          </button>
        </div>
        <div class="flex items-center space-x-2">
          <button v-if="isStaff" type="button" class="btn-outline" @click="router.push('/audit')">去审核</button>
          <button v-if="isStaff" type="button" class="btn-outline" @click="showBatchModal = true">
            <i class="fas fa-file-import mr-2"></i>批量导入
          </button>
          <button type="button" class="btn-outline" @click="loadDownloadRanking">
            <i class="fas fa-trophy mr-2 text-yellow-500"></i>下载排行
          </button>
          <button class="btn-black" @click="showUploadModal = true">
            <i class="fas fa-upload mr-2"></i>{{ isStaff ? '上传资料' : '上传作品' }}
          </button>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-12 gap-6">
      <!-- 左侧资源列表 -->
      <div class="col-span-4">
        <div class="ui-card" style="max-height: 700px; overflow-y: auto;">
          <h3 class="text-sm font-bold mb-4">{{ isStaff ? '资源列表（含未审核）' : '资源列表' }}</h3>
          <div v-if="loading" class="text-center py-8">
            <i class="fas fa-spinner fa-spin text-blue-500"></i>
          </div>
          <div v-else>
            <div v-if="resources.length === 0" class="empty-state">
              <i class="fas fa-folder-open empty-icon"></i>
              <p class="text-sm text-gray-400">{{ isStaff ? '暂无资源' : '暂无资源，快去上传吧' }}</p>
            </div>
            <div v-else class="space-y-3">
              <div
                v-for="item in resources"
                :key="item.id"
                class="p-3 border rounded cursor-pointer transition-all"
                :class="selectedResource?.id === item.id ? 'border-blue-500 bg-blue-50' : 'hover:bg-gray-50'"
                @click="selectResource(item)"
              >
                <div class="flex items-center justify-between mb-1">
                  <div class="flex items-center space-x-2">
                    <span class="px-2 py-0.5 text-[10px] rounded" :class="getCategoryClass(item.category)">
                      {{ getCategoryLabel(item.category) }}
                    </span>
                    <span
                      v-if="showAuditStatus"
                      class="px-2 py-0.5 text-[10px] rounded"
                      :class="getAuditStatusClass(item.audit_status)"
                    >
                      {{ getAuditStatusLabel(item.audit_status) }}
                    </span>
                  </div>
                  <i v-if="!item.is_downloadable" class="fas fa-lock text-[10px] text-gray-400"></i>
                </div>
                <h4 class="text-sm font-medium mb-1">{{ item.title }}</h4>
                <p class="text-[10px] text-gray-400">{{ item.team_members || '个人项目' }}</p>
                <div v-if="item.tags" class="flex flex-wrap gap-1 mt-1">
                  <span v-for="tag in (item.tags || '').split(',').filter(t => t)" :key="tag"
                        class="px-1.5 py-0.5 text-[10px] rounded-full bg-blue-100 text-blue-600">
                    {{ tag }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧沉浸式预览区 -->
      <div class="col-span-8">
        <div class="ui-card" style="min-height: 700px;">
          <template v-if="selectedResource">
            <!-- 预览头部 -->
            <div class="flex items-center justify-between mb-4 pb-4 border-b">
              <div>
                <h3 class="text-lg font-bold">{{ selectedResource.title }}</h3>
                <p class="text-sm text-gray-500 mt-1">{{ selectedResource.team_members || '个人项目' }}</p>
                <p v-if="selectedResource.description" class="text-xs text-gray-400 mt-1">{{ selectedResource.description }}</p>
                <div v-if="selectedResource.tags" class="flex flex-wrap gap-1 mt-2">
                  <span v-for="tag in (selectedResource.tags || '').split(',').filter(t => t)" :key="tag"
                        class="px-2 py-0.5 text-xs rounded-full bg-blue-100 text-blue-600">
                    {{ tag }}
                  </span>
                </div>
                <p v-if="showAuditStatus" class="text-[11px] mt-1" :class="getAuditStatusTextClass(selectedResource.audit_status)">
                  状态：{{ getAuditStatusLabel(selectedResource.audit_status) }}
                </p>
              </div>
              <div class="flex space-x-2">
                <button class="btn-outline" @click="shareResource">
                  <i class="fas fa-share-alt mr-2"></i>分享
                </button>
              </div>
            </div>

            <!-- Tab切换：成果介绍 vs 实际作品 -->
            <div v-if="hasMultiFiles(selectedResource)" class="mb-4">
              <div class="flex border-b">
                <button
                  class="px-4 py-2 text-sm font-medium border-b-2 transition-colors"
                  :class="worksSubTab === 'intro' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                  @click="worksSubTab = 'intro'"
                >
                  <i class="fas fa-file-powerpoint mr-2 text-orange-500"></i>成果介绍
                </button>
                <button
                  class="px-4 py-2 text-sm font-medium border-b-2 transition-colors"
                  :class="worksSubTab === 'work' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                  @click="worksSubTab = 'work'"
                >
                  <i class="fas fa-photo-video mr-2 text-purple-500"></i>实际作品
                  <span v-if="getWorkFileCount(selectedResource) > 0" class="ml-1 px-1.5 py-0.5 text-xs bg-purple-100 text-purple-600 rounded">{{ getWorkFileCount(selectedResource) }}</span>
                </button>
              </div>
            </div>

            <!-- Tab内容区 -->
            <div class="preview-container">
              <!-- 成果介绍Tab（PPT预览） -->
              <div v-if="!hasMultiFiles(selectedResource) || worksSubTab === 'intro'" class="tab-content">
                <div v-if="selectedResource.ppt_url || selectedResource.file_url" class="space-y-4">
                  <!-- PPT预览 -->
                  <div v-if="getPptFile(selectedResource)" class="ppt-preview">
                    <div class="flex items-center justify-center h-[450px] bg-gray-50 rounded">
                      <div class="text-center">
                        <i class="fas fa-file-powerpoint text-6xl text-orange-500 mb-4"></i>
                        <p class="text-gray-600">PPT 成果介绍</p>
                        <p class="text-sm text-gray-400 mt-2">点击下方按钮下载查看完整内容</p>
                        <button v-if="selectedResource.is_downloadable" class="btn-black mt-4" @click="downloadFileByUrl(getPptFile(selectedResource), 'ppt')">
                          <i class="fas fa-download mr-2"></i>下载PPT
                        </button>
                      </div>
                    </div>
                  </div>
                  <!-- 文档预览 -->
                  <div v-if="selectedResource.doc_url || selectedResource.file_url" class="doc-section mt-4">
                    <h4 class="text-sm font-medium mb-2 flex items-center">
                      <i class="fas fa-file-word text-blue-500 mr-2"></i>说明文档
                    </h4>
                    <div v-if="docLoading" class="flex items-center justify-center h-[300px] bg-gray-50 rounded">
                      <i class="fas fa-spinner fa-spin text-blue-500"></i>
                    </div>
                    <div v-else-if="docHtml" class="docx-viewer w-full h-[300px] border rounded bg-white overflow-auto p-4" v-html="docHtml"></div>
                    <div v-else class="flex items-center justify-center h-[200px] bg-gray-50 rounded">
                      <button v-if="selectedResource.is_downloadable" class="btn-outline" @click="downloadFileByUrl(selectedResource.doc_url || selectedResource.file_url, 'doc')">
                        <i class="fas fa-download mr-2"></i>下载文档
                      </button>
                    </div>
                  </div>
                </div>
                <div v-else class="flex flex-col items-center justify-center h-[400px] bg-gray-50 rounded">
                  <i class="fas fa-file-powerpoint text-6xl text-gray-300 mb-4"></i>
                  <p class="text-gray-500">暂无成果介绍文件</p>
                </div>
              </div>

              <!-- 实际作品Tab（视频/图片/代码） -->
              <div v-if="hasMultiFiles(selectedResource) && worksSubTab === 'work'" class="tab-content">
                <div class="space-y-6">
                  <!-- 视频展示 -->
                  <div v-if="selectedResource.video_url" class="video-section">
                    <h4 class="text-sm font-medium mb-2 flex items-center">
                      <i class="fas fa-video text-red-500 mr-2"></i>作品视频
                    </h4>
                    <div class="bg-gray-900 rounded-lg p-1">
                      <video :src="buildFileUrl(selectedResource.video_url)" controls class="w-full max-h-[350px] rounded" preload="metadata">
                        您的浏览器不支持视频播放
                      </video>
                    </div>
                    <button v-if="selectedResource.is_downloadable" class="btn-outline mt-2" @click="downloadFileByUrl(selectedResource.video_url, 'video')">
                      <i class="fas fa-download mr-2"></i>下载视频
                    </button>
                  </div>

                  <!-- 图片集展示 -->
                  <div v-if="selectedResource.image_urls" class="images-section">
                    <h4 class="text-sm font-medium mb-2 flex items-center">
                      <i class="fas fa-images text-green-500 mr-2"></i>作品图片
                      <span class="text-xs text-gray-400 ml-2">({{ getImageList(selectedResource).length }}张)</span>
                    </h4>
                    <div class="grid grid-cols-3 gap-2">
                      <div
                        v-for="(img, idx) in getImageList(selectedResource)"
                        :key="idx"
                        class="aspect-video bg-gray-100 rounded overflow-hidden cursor-pointer hover:opacity-90 transition-opacity"
                        @click="openImagePreview(img)"
                      >
                        <img :src="buildFileUrl(img)" class="w-full h-full object-cover" @error="handleImageError($event)">
                      </div>
                    </div>
                  </div>

                  <!-- 代码包 -->
                  <div v-if="selectedResource.code_url" class="code-section">
                    <h4 class="text-sm font-medium mb-2 flex items-center">
                      <i class="fas fa-code text-gray-600 mr-2"></i>代码文件
                    </h4>
                    <div class="flex items-center justify-between bg-gray-50 rounded p-3">
                      <div class="flex items-center">
                        <i class="fas fa-file-archive text-yellow-500 mr-3"></i>
                        <span class="text-sm">项目代码.zip</span>
                      </div>
                      <button v-if="selectedResource.is_downloadable" class="btn-outline text-sm" @click="downloadFileByUrl(selectedResource.code_url, 'code')">
                        <i class="fas fa-download mr-1"></i>下载
                      </button>
                    </div>
                  </div>

                  <!-- 无实际作品 -->
                  <div v-if="!selectedResource.video_url && !selectedResource.image_urls && !selectedResource.code_url" class="flex flex-col items-center justify-center h-[300px] bg-gray-50 rounded">
                    <i class="fas fa-box-open text-5xl text-gray-300 mb-4"></i>
                    <p class="text-gray-500">暂无实际作品文件</p>
                  </div>
                </div>
              </div>
            </div>

            <!-- 保护提示 -->
            <div v-if="!selectedResource.is_downloadable" class="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded flex items-center">
              <i class="fas fa-shield-alt text-yellow-600 mr-2"></i>
              <span class="text-sm text-yellow-700">该资源为导论A优秀作品，仅支持在线预览，禁止下载传播</span>
            </div>

            <!-- 评分与评论 -->
            <div class="mt-6 border-t pt-4">
              <h4 class="text-sm font-medium mb-3 flex items-center">
                <i class="fas fa-star text-yellow-500 mr-2"></i>评分与评论
                <span v-if="getRatingStats().count > 0" class="ml-2 text-xs text-gray-500">
                  {{ getRatingStats().avg }}分 ({{ getRatingStats().count }}条)
                </span>
              </h4>

              <!-- 评分统计 -->
              <div v-if="getRatingStats().count > 0" class="flex items-center space-x-4 mb-4 p-3 bg-yellow-50 rounded">
                <div class="text-3xl font-bold text-yellow-600">{{ getRatingStats().avg }}</div>
                <div>
                  <div class="flex text-yellow-400">
                    <i v-for="i in 5" :key="i"
                       :class="i <= Math.round(getRatingStats().avg) ? 'fas' : 'far'"
                       class="fa-star"></i>
                  </div>
                  <p class="text-xs text-gray-500 mt-1">{{ getRatingStats().count }} 个评分</p>
                </div>
              </div>

              <!-- 发表评论 -->
              <div class="mb-4 p-3 bg-gray-50 rounded">
                <div class="flex items-center mb-2">
                  <span class="text-sm text-gray-600 mr-3">我的评分:</span>
                  <div class="flex text-gray-400 cursor-pointer">
                    <i v-for="i in 5" :key="i"
                       @click="commentRating = i"
                       :class="[i <= commentRating ? 'fas text-yellow-400' : 'far', 'fa-star mr-1']"></i>
                  </div>
                </div>
                <textarea v-model="commentContent" class="w-full px-3 py-2 border rounded text-sm"
                          rows="2" placeholder="发表你的看法..."></textarea>
                <button @click="submitComment(selectedResource.id)"
                        class="mt-2 px-4 py-1.5 bg-blue-600 text-white text-sm rounded hover:bg-blue-700">
                  发表评论
                </button>
              </div>

              <!-- 评论列表 -->
              <div v-if="commentLoading" class="text-center py-4 text-gray-500">
                <i class="fas fa-spinner fa-spin"></i> 加载中...
              </div>
              <div v-else-if="resourceComments.length === 0" class="text-center py-4 text-gray-400 text-sm">
                暂无评论，我来发表第一个
              </div>
              <div v-else class="space-y-3 max-h-[300px] overflow-y-auto">
                <div v-for="comment in resourceComments" :key="comment.id" class="border-b pb-3">
                  <div class="flex items-center justify-between">
                    <div class="flex items-center">
                      <div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center text-blue-600 font-medium">
                        {{ comment.user_name?.charAt(0) || 'U' }}
                      </div>
                      <span class="ml-2 text-sm font-medium">{{ comment.user_name || '匿名用户' }}</span>
                      <div class="flex text-yellow-400 text-xs ml-2">
                        <i v-for="i in 5" :key="i"
                           :class="i <= (comment.rating || 0) ? 'fas' : 'far'"
                           class="fa-star"></i>
                      </div>
                    </div>
                    <div class="flex items-center">
                      <span class="text-xs text-gray-400">{{ formatDate(comment.created_at) }}</span>
                      <button v-if="comment.can_delete" @click="deleteComment(selectedResource.id, comment.id)" class="ml-2 text-xs text-red-400 hover:text-red-600">
                        <i class="fas fa-trash"></i>
                      </button>
                    </div>
                  </div>
                  <p class="mt-2 text-sm text-gray-700">{{ comment.content }}</p>
                </div>
              </div>
            </div>
          </template>

          <!-- 未选中资源 -->
          <div v-else class="flex flex-col items-center justify-center" style="height: 600px;">
            <i class="fas fa-file-import text-6xl text-gray-200 mb-4"></i>
            <p class="text-gray-400">从左侧选择一个资源查看详情</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 分页 -->
    <div v-if="totalPages > 1" class="flex justify-center mt-6 space-x-2">
      <button
        v-for="page in totalPages"
        :key="page"
        class="w-8 h-8 rounded text-sm"
        :class="currentPage === page ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
        @click="changePage(page)"
      >
        {{ page }}
      </button>
    </div>
    </div>

    <!-- 我的备课内容 -->
    <div v-if="topTab === 'teaching'" class="teaching-resources">
      <!-- 筛选器区 -->
      <div class="ui-card mb-6">
        <div class="flex items-center justify-between">
          <div class="flex items-center space-x-4">
            <select v-model="teachingFilterType" @change="loadTeachingResources" class="px-3 py-2 border border-gray-200 rounded text-sm">
              <option value="">全部类型</option>
              <option value="SLIDE">课件</option>
              <option value="LESSON_PLAN">教案</option>
              <option value="REFERENCE">参考资料</option>
              <option value="VIDEO">视频</option>
              <option value="OTHER">其他</option>
            </select>
            <select v-model="teachingFilterStatus" @change="loadTeachingResources" class="px-3 py-2 border border-gray-200 rounded text-sm">
              <option value="">全部状态</option>
              <option value="DRAFT">草稿（仅自己可见）</option>
              <option value="APPROVED">已公布（学生可见）</option>
            </select>
            <div class="relative">
              <input
                v-model="teachingSearchKeyword"
                @input="handleTeachingSearch"
                type="text"
                placeholder="搜索资源名称..."
                class="px-3 py-2 border border-gray-200 rounded text-sm w-64 pr-8"
              >
              <i class="fas fa-search absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm"></i>
            </div>
          </div>
          <div class="flex items-center space-x-2">
            <button
              type="button"
              class="btn-outline text-red-500 hover:text-red-600 disabled:opacity-50 disabled:cursor-not-allowed"
              :disabled="teachingSelectedCount === 0 || teachingDeleting"
              @click="confirmTeachingBatchDelete"
            >
              <i class="fas fa-trash mr-2"></i>批量删除<span v-if="teachingSelectedCount > 0">（{{ teachingSelectedCount }}）</span>
            </button>
            <button class="btn-black" @click="showTeachingUploadModal = true">
              <i class="fas fa-upload mr-2"></i>上传资料
            </button>
          </div>
        </div>
      </div>

      <div class="grid grid-cols-12 gap-6">
        <!-- 左侧资源列表 -->
        <div class="col-span-4">
          <div class="ui-card" style="max-height: 700px; overflow-y: auto;">
            <div class="flex items-center justify-between mb-4">
              <h3 class="text-sm font-bold">我的教学资源</h3>
              <label class="flex items-center text-xs text-gray-500 select-none" @click.stop>
                <input
                  type="checkbox"
                  class="w-4 h-4 mr-2"
                  :checked="teachingAllPageSelected"
                  @change="toggleTeachingSelectAllOnPage($event.target.checked)"
                >
                全选本页
              </label>
            </div>
            <div v-if="teachingLoading" class="text-center py-8">
              <i class="fas fa-spinner fa-spin text-blue-500"></i>
            </div>
            <div v-else>
              <div v-if="teachingResources.length === 0" class="empty-state">
                <i class="fas fa-folder-open empty-icon"></i>
                <p class="text-sm text-gray-400">暂无教学资源，点击上方按钮上传</p>
              </div>
              <div v-else class="space-y-3">
                <div
                  v-for="item in teachingResources"
                  :key="item.id"
                  class="p-3 border rounded cursor-pointer transition-all"
                  :class="teachingSelectedResource?.id === item.id ? 'border-blue-500 bg-blue-50' : 'hover:bg-gray-50'"
                  @click="selectTeachingResource(item)"
                >
                  <div class="flex items-center justify-between mb-1">
                    <div class="flex items-center space-x-2">
                      <label class="flex items-center" @click.stop>
                        <input
                          type="checkbox"
                          class="w-4 h-4"
                          :checked="isTeachingSelected(item.id)"
                          @change="toggleTeachingSelectItem(item.id, $event.target.checked)"
                        >
                      </label>
                      <span class="px-2 py-0.5 text-[10px] rounded" :class="getTypeClass(item.resource_type)">
                        {{ getTypeLabel(item.resource_type) }}
                      </span>
                    </div>
                    <span
                      class="px-2 py-0.5 text-[10px] rounded"
                      :class="item.audit_status === 'APPROVED' ? 'bg-green-50 text-green-600' : 'bg-gray-100 text-gray-500'"
                    >
                      {{ item.audit_status === 'APPROVED' ? '已公布' : '草稿' }}
                    </span>
                  </div>
                  <h4 class="text-sm font-medium mb-1">{{ item.title }}</h4>
                  <p class="text-[10px] text-gray-400">{{ formatDate(item.created_at) }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 右侧详情预览区 -->
        <div class="col-span-8">
          <div class="ui-card" style="min-height: 700px;">
            <template v-if="teachingSelectedResource">
              <!-- 预览头部 -->
              <div class="flex items-center justify-between mb-4 pb-4 border-b">
                <div>
                  <h3 class="text-lg font-bold">{{ teachingSelectedResource.title }}</h3>
                  <p class="text-sm text-gray-500 mt-1">{{ getTypeLabel(teachingSelectedResource.resource_type) }}</p>
                  <p v-if="teachingSelectedResource.description" class="text-xs text-gray-400 mt-1">{{ teachingSelectedResource.description }}</p>
                </div>
                <div class="flex space-x-2">
                  <button class="btn-outline" @click="downloadTeachingResource">
                    <i class="fas fa-download mr-2"></i>下载资料
                  </button>
                  <button class="btn-outline" @click="toggleTeachingPublish">
                    <i :class="teachingSelectedResource.audit_status === 'APPROVED' ? 'fas fa-eye-slash mr-2' : 'fas fa-share-alt mr-2'"></i>
                    {{ teachingSelectedResource.audit_status === 'APPROVED' ? '取消公布' : '公布给学生' }}
                  </button>
                  <button class="btn-outline" @click="editTeachingResource">
                    <i class="fas fa-edit mr-2"></i>编辑
                  </button>
                  <button class="btn-outline text-red-500 hover:text-red-600" @click="confirmTeachingDelete">
                    <i class="fas fa-trash mr-2"></i>删除
                  </button>
                </div>
              </div>

              <!-- 资源预览 -->
              <div class="preview-container">
                <!-- PDF/PPT预览 -->
                <div v-if="isDocType(teachingSelectedResource.resource_type)" class="space-y-4">
                  <div class="flex items-center justify-center h-[450px] bg-gray-50 rounded">
                    <div class="text-center">
                      <i :class="getTypeIcon(teachingSelectedResource.resource_type) + ' text-6xl text-blue-500 mb-4'"></i>
                      <p class="text-gray-600">{{ getTypeLabel(teachingSelectedResource.resource_type) }}</p>
                      <p class="text-sm text-gray-400 mt-2">点击下方按钮下载查看完整内容</p>
                      <button class="btn-black mt-4" @click="downloadTeachingResource">
                        <i class="fas fa-download mr-2"></i>下载资料
                      </button>
                    </div>
                  </div>
                </div>

                <!-- 视频预览 -->
                <div v-else-if="teachingSelectedResource.resource_type === 'VIDEO'" class="video-section">
                  <div class="bg-gray-900 rounded-lg p-1">
                    <video :src="buildFileUrl(teachingSelectedResource.file_url)" controls class="w-full max-h-[400px] rounded" preload="metadata">
                      您的浏览器不支持视频播放
                    </video>
                  </div>
                  <div class="mt-3 flex justify-center">
                    <button class="btn-outline" @click="downloadTeachingResource">
                      <i class="fas fa-download mr-2"></i>下载视频
                    </button>
                  </div>
                </div>

                <!-- 图片预览 -->
                <div v-else-if="teachingSelectedResource.image_urls" class="images-section">
                  <h4 class="text-sm font-medium mb-2 flex items-center">
                    <i class="fas fa-images text-green-500 mr-2"></i>资源图片
                    <span class="text-xs text-gray-400 ml-2">({{ getImageList(teachingSelectedResource).length }}张)</span>
                  </h4>
                  <div class="grid grid-cols-3 gap-2">
                    <div
                      v-for="(img, idx) in getImageList(teachingSelectedResource)"
                      :key="idx"
                      class="aspect-video bg-gray-100 rounded overflow-hidden cursor-pointer hover:opacity-90 transition-opacity relative group"
                      @click="openTeachingImagePreview(img)"
                    >
                      <img :src="buildFileUrl(img)" class="w-full h-full object-cover" @error="handleImageError($event)">
                      <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-opacity flex items-center justify-center">
                        <i class="fas fa-search-plus text-white opacity-0 group-hover:opacity-100 text-lg"></i>
                      </div>
                    </div>
                  </div>
                  <div class="mt-3 flex justify-center">
                    <button class="btn-outline" @click="downloadTeachingResource">
                      <i class="fas fa-download mr-2"></i>下载图片
                    </button>
                  </div>
                </div>

                <!-- 无文件 -->
                <div v-else class="flex flex-col items-center justify-center h-[300px] bg-gray-50 rounded">
                  <i class="fas fa-file text-5xl text-gray-300 mb-4"></i>
                  <p class="text-gray-500">暂无预览文件</p>
                </div>
              </div>

              <!-- 状态提示 -->
              <div v-if="teachingSelectedResource.audit_status !== 'APPROVED'" class="mt-4 p-3 bg-gray-50 border border-gray-200 rounded flex items-center">
                <i class="fas fa-lock text-gray-500 mr-2"></i>
                <span class="text-sm text-gray-600">该资源为草稿状态，仅您自己可见。点击"公布给学生"可让学生查看。</span>
              </div>
              <div v-else class="mt-4 p-3 bg-green-50 border border-green-200 rounded flex items-center">
                <i class="fas fa-check-circle text-green-600 mr-2"></i>
                <span class="text-sm text-green-700">该资源已公布，学生可以在资源大厅中查看。</span>
              </div>
            </template>

            <!-- 未选中资源 -->
            <div v-else class="flex flex-col items-center justify-center" style="height: 600px;">
              <i class="fas fa-book text-6xl text-gray-200 mb-4"></i>
              <p class="text-gray-400">从左侧选择一个资源查看详情</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="teachingTotalPages > 1" class="flex justify-center mt-6 space-x-2">
        <button
          v-for="page in teachingTotalPages"
          :key="page"
          class="w-8 h-8 rounded text-sm"
          :class="teachingCurrentPage === page ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
          @click="changeTeachingPage(page)"
        >
          {{ page }}
        </button>
      </div>
    </div>

    <!-- 我的备课上传弹窗 -->
    <div v-if="showTeachingUploadModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showTeachingUploadModal = false">
      <div class="bg-white rounded-lg p-6 w-[600px] max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-bold mb-4">{{ teachingEditingResource ? '编辑教学资源' : '上传教学资源' }}</h3>
        <form @submit.prevent="handleTeachingSubmit">
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium mb-2">资源标题 <span class="text-red-500">*</span></label>
              <input v-model="teachingUploadForm.title" type="text" class="w-full px-3 py-2 border rounded" required>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">资源类型 <span class="text-red-500">*</span></label>
              <select v-model="teachingUploadForm.resource_type" class="w-full px-3 py-2 border rounded">
                <option value="SLIDE">课件</option>
                <option value="LESSON_PLAN">教案</option>
                <option value="REFERENCE">参考资料</option>
                <option value="VIDEO">视频</option>
                <option value="OTHER">其他</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">资源描述</label>
              <textarea v-model="teachingUploadForm.description" class="w-full px-3 py-2 border rounded" rows="2" placeholder="简单描述资源内容..."></textarea>
            </div>
            <div v-if="!teachingEditingResource">
              <label class="block text-sm font-medium mb-2">选择文件 <span class="text-red-500">*</span></label>
              <input
                type="file"
                :accept="getTeachingAcceptTypes()"
                class="w-full px-3 py-2 border rounded"
                @change="handleTeachingFileChange"
              >
              <p class="text-xs text-gray-400 mt-1">{{ getTeachingAcceptHint() }}</p>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">
                <input type="checkbox" v-model="teachingUploadForm.publish_now" class="mr-2">立即公布给学生
              </label>
              <p class="text-xs text-gray-400">如果不勾选，资源将作为草稿保存，仅您自己可见</p>
            </div>
          </div>

          <div class="flex justify-end space-x-2 mt-6">
            <button type="button" class="btn-outline" @click="closeTeachingUploadModal">取消</button>
            <button type="submit" class="btn-black" :disabled="teachingSubmitting">
              {{ teachingSubmitting ? '提交中...' : '提交' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 我的备课删除确认弹窗 -->
    <div v-if="showTeachingDeleteModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showTeachingDeleteModal = false">
      <div class="bg-white rounded-lg p-6 w-[400px]">
        <h3 class="text-lg font-bold mb-4">确认删除</h3>
        <p v-if="teachingDeleteMode === 'single'" class="text-gray-600 mb-6">确定要删除资源 "{{ teachingSelectedResource?.title }}" 吗？此操作不可恢复。</p>
        <p v-else class="text-gray-600 mb-6">确定要删除已选 {{ teachingSelectedCount }} 个资源吗？此操作不可恢复。</p>
        <div class="flex justify-end space-x-2">
          <button type="button" class="btn-outline" @click="showTeachingDeleteModal = false">取消</button>
          <button
            type="button"
            class="px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="teachingDeleting"
            @click="handleTeachingDeleteConfirm"
          >
            确定删除
          </button>
        </div>
      </div>
    </div>

    <!-- 上传弹窗（支持多文件） -->
    <teleport to="body">
    <div v-if="showUploadModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showUploadModal = false">
      <div class="bg-white rounded-lg p-6 w-[600px] max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-bold mb-4">上传作品</h3>
        <form @submit.prevent="handleMultiUpload">
          <div class="grid grid-cols-2 gap-4">
            <div class="col-span-2">
              <label class="block text-sm font-medium mb-2">项目标题 <span class="text-red-500">*</span></label>
              <input v-model="uploadForm.title" type="text" class="w-full px-3 py-2 border rounded" required>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">团队成员</label>
              <input v-model="uploadForm.team_members" type="text" class="w-full px-3 py-2 border rounded" placeholder="用逗号分隔，如：张三、李四">
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">作品类型 <span class="text-red-500">*</span></label>
              <select v-model="uploadForm.category" class="w-full px-3 py-2 border rounded">
                <option value="NORMAL">一般资源</option>
                <option value="PRACTICE">实践创新</option>
                <option value="INTRO_A">导论A优秀作品</option>
              </select>
            </div>
            <div class="col-span-2">
              <label class="block text-sm font-medium mb-2">作品描述</label>
              <textarea v-model="uploadForm.description" class="w-full px-3 py-2 border rounded" rows="2" placeholder="简单描述作品内容..."></textarea>
            </div>
            <div class="col-span-2">
              <label class="block text-sm font-medium mb-2">作品标签（可多选）</label>
              <div class="flex flex-wrap gap-2">
                <button
                  v-for="tag in availableTags"
                  :key="tag"
                  type="button"
                  @click="toggleUploadTag(tag)"
                  class="px-3 py-1 text-sm rounded-full border transition-colors"
                  :class="selectedTags.includes(tag)
                    ? 'bg-blue-600 text-white border-blue-600'
                    : 'bg-white text-gray-600 border-gray-300 hover:border-blue-400'"
                >
                  {{ tag }}
                </button>
              </div>
              <p class="text-xs text-gray-400 mt-1">选择合适的标签有助于作品被更多人发现</p>
            </div>
          </div>

          <!-- 成果介绍区 -->
          <div class="mb-4 p-3 bg-orange-50 rounded border border-orange-100">
            <h4 class="text-sm font-medium mb-3 flex items-center">
              <i class="fas fa-file-powerpoint text-orange-500 mr-2"></i>成果介绍（必填）
            </h4>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs text-gray-600 mb-1">PPT文件 <span class="text-red-500">*</span></label>
                <div
                  class="relative border-2 border-dashed rounded-lg p-3 text-center transition-all cursor-pointer"
                  :class="uploadForm.pptFile ? 'border-green-400 bg-green-50' : isDraggingOver === 'ppt' ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'"
                  @dragover.prevent="handleDragOver($event, 'ppt')"
                  @dragleave="handleDragLeave"
                  @drop.prevent="handleDrop($event, 'ppt')"
                  @click="$refs.pptInput.click()"
                >
                  <input type="file" ref="pptInput" accept=".ppt,.pptx" class="hidden" @change="e => handleFileChange(e, 'ppt')">
                  <template v-if="uploadForm.pptFile">
                    <i class="fas fa-check-circle text-green-500 text-xl mb-1"></i>
                    <p class="text-xs text-green-700 font-medium">{{ uploadForm.pptFile.name }}</p>
                    <p class="text-[10px] text-gray-400 mt-0.5">{{ formatFileSize(uploadForm.pptFile.size) }}</p>
                  </template>
                  <template v-else>
                    <i class="fas fa-cloud-upload-alt text-gray-400 text-xl mb-1"></i>
                    <p class="text-xs text-gray-600">拖拽文件或<span class="text-blue-500">点击选择</span></p>
                    <p class="text-[10px] text-gray-400 mt-0.5">支持 .ppt, .pptx 格式</p>
                  </template>
                </div>
                <p class="text-[10px] text-gray-400 mt-1">必填，这是成果的入口介绍</p>
              </div>
              <div>
                <label class="block text-xs text-gray-600 mb-1">说明文档（可选）</label>
                <div
                  class="relative border-2 border-dashed rounded-lg p-3 text-center transition-all cursor-pointer"
                  :class="uploadForm.docFile ? 'border-green-400 bg-green-50' : isDraggingOver === 'doc' ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'"
                  @dragover.prevent="handleDragOver($event, 'doc')"
                  @dragleave="handleDragLeave"
                  @drop.prevent="handleDrop($event, 'doc')"
                  @click="$refs.docInput.click()"
                >
                  <input type="file" ref="docInput" accept=".doc,.docx,.pdf" class="hidden" @change="e => handleFileChange(e, 'doc')">
                  <template v-if="uploadForm.docFile">
                    <i class="fas fa-check-circle text-green-500 text-xl mb-1"></i>
                    <p class="text-xs text-green-700 font-medium">{{ uploadForm.docFile.name }}</p>
                    <p class="text-[10px] text-gray-400 mt-0.5">{{ formatFileSize(uploadForm.docFile.size) }}</p>
                  </template>
                  <template v-else>
                    <i class="fas fa-cloud-upload-alt text-gray-400 text-xl mb-1"></i>
                    <p class="text-xs text-gray-600">拖拽文件或<span class="text-blue-500">点击选择</span></p>
                    <p class="text-[10px] text-gray-400 mt-0.5">支持 .doc, .docx, .pdf</p>
                  </template>
                </div>
              </div>
            </div>
          </div>

          <!-- 实际作品区 -->
          <div class="mb-4 p-3 bg-purple-50 rounded border border-purple-100">
            <h4 class="text-sm font-medium mb-3 flex items-center">
              <i class="fas fa-photo-video text-purple-500 mr-2"></i>实际作品（可选）
            </h4>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-xs text-gray-600 mb-1">视频文件</label>
                <div
                  class="relative border-2 border-dashed rounded-lg p-3 text-center transition-all cursor-pointer"
                  :class="uploadForm.videoFile ? 'border-green-400 bg-green-50' : isDraggingOver === 'video' ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'"
                  @dragover.prevent="handleDragOver($event, 'video')"
                  @dragleave="handleDragLeave"
                  @drop.prevent="handleDrop($event, 'video')"
                  @click="$refs.videoInput.click()"
                >
                  <input type="file" ref="videoInput" accept="video/*" class="hidden" @change="e => handleFileChange(e, 'video')">
                  <template v-if="uploadForm.videoFile">
                    <i class="fas fa-check-circle text-green-500 text-xl mb-1"></i>
                    <p class="text-xs text-green-700 font-medium">{{ uploadForm.videoFile.name }}</p>
                    <p class="text-[10px] text-gray-400 mt-0.5">{{ formatFileSize(uploadForm.videoFile.size) }}</p>
                  </template>
                  <template v-else>
                    <i class="fas fa-cloud-upload-alt text-gray-400 text-xl mb-1"></i>
                    <p class="text-xs text-gray-600">拖拽文件或<span class="text-blue-500">点击选择</span></p>
                    <p class="text-[10px] text-gray-400 mt-0.5">支持视频格式</p>
                  </template>
                </div>
              </div>
              <div>
                <label class="block text-xs text-gray-600 mb-1">代码压缩包</label>
                <div
                  class="relative border-2 border-dashed rounded-lg p-3 text-center transition-all cursor-pointer"
                  :class="uploadForm.codeFile ? 'border-green-400 bg-green-50' : isDraggingOver === 'code' ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'"
                  @dragover.prevent="handleDragOver($event, 'code')"
                  @dragleave="handleDragLeave"
                  @drop.prevent="handleDrop($event, 'code')"
                  @click="$refs.codeInput.click()"
                >
                  <input type="file" ref="codeInput" accept=".zip,.rar,.7z" class="hidden" @change="e => handleFileChange(e, 'code')">
                  <template v-if="uploadForm.codeFile">
                    <i class="fas fa-check-circle text-green-500 text-xl mb-1"></i>
                    <p class="text-xs text-green-700 font-medium">{{ uploadForm.codeFile.name }}</p>
                    <p class="text-[10px] text-gray-400 mt-0.5">{{ formatFileSize(uploadForm.codeFile.size) }}</p>
                  </template>
                  <template v-else>
                    <i class="fas fa-cloud-upload-alt text-gray-400 text-xl mb-1"></i>
                    <p class="text-xs text-gray-600">拖拽文件或<span class="text-blue-500">点击选择</span></p>
                    <p class="text-[10px] text-gray-400 mt-0.5">支持 .zip, .rar, .7z</p>
                  </template>
                </div>
              </div>
              <div class="col-span-2">
                <label class="block text-xs text-gray-600 mb-1">图片集（可多选）</label>
                <div
                  class="relative border-2 border-dashed rounded-lg p-3 text-center transition-all cursor-pointer"
                  :class="uploadForm.imageFiles?.length ? 'border-green-400 bg-green-50' : isDraggingOver === 'images' ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'"
                  @dragover.prevent="handleDragOver($event, 'images')"
                  @dragleave="handleDragLeave"
                  @drop.prevent="handleDrop($event, 'images')"
                  @click="$refs.imagesInput.click()"
                >
                  <input type="file" ref="imagesInput" accept="image/*" multiple class="hidden" @change="e => handleFileChange(e, 'images')">
                  <template v-if="uploadForm.imageFiles?.length">
                    <i class="fas fa-check-circle text-green-500 text-xl mb-1"></i>
                    <p class="text-xs text-green-700 font-medium">已选择 {{ uploadForm.imageFiles.length }} 张图片</p>
                    <p class="text-[10px] text-gray-400 mt-0.5">{{ formatFileSize(uploadForm.imageFiles.reduce((sum, f) => sum + f.size, 0)) }}</p>
                  </template>
                  <template v-else>
                    <i class="fas fa-cloud-upload-alt text-gray-400 text-xl mb-1"></i>
                    <p class="text-xs text-gray-600">拖拽图片或<span class="text-blue-500">点击选择</span></p>
                    <p class="text-[10px] text-gray-400 mt-0.5">支持多选图片格式</p>
                  </template>
                </div>
              </div>
            </div>
          </div>

          <!-- 上传进度条 -->
          <div v-if="uploading" class="mb-4 p-3 bg-blue-50 rounded border border-blue-100">
            <div class="flex items-center justify-between mb-2">
              <span class="text-sm text-blue-700 flex items-center">
                <i class="fas fa-spinner fa-spin mr-2"></i>上传中...
              </span>
              <span class="text-sm text-blue-700 font-medium">{{ Math.round(uploadProgress.total) }}%</span>
            </div>
            <div class="w-full bg-blue-200 rounded-full h-2">
              <div class="bg-blue-600 h-2 rounded-full transition-all duration-300" :style="{ width: uploadProgress.total + '%' }"></div>
            </div>
            <div class="grid grid-cols-5 gap-2 mt-2 text-xs">
              <div class="text-center" :class="uploadProgress.ppt === 100 ? 'text-green-600 font-medium' : 'text-gray-500'">
                <i :class="uploadProgress.ppt === 100 ? 'fas fa-check-circle text-green-500' : 'far fa-circle'"></i> PPT {{ Math.round(uploadProgress.ppt) }}%
              </div>
              <div class="text-center" :class="uploadProgress.doc === 100 ? 'text-green-600 font-medium' : 'text-gray-500'">
                <i :class="uploadProgress.doc === 100 ? 'fas fa-check-circle text-green-500' : 'far fa-circle'"></i> 文档 {{ Math.round(uploadProgress.doc) }}%
              </div>
              <div class="text-center" :class="uploadProgress.video === 100 ? 'text-green-600 font-medium' : 'text-gray-500'">
                <i :class="uploadProgress.video === 100 ? 'fas fa-check-circle text-green-500' : 'far fa-circle'"></i> 视频 {{ Math.round(uploadProgress.video) }}%
              </div>
              <div class="text-center" :class="uploadProgress.code === 100 ? 'text-green-600 font-medium' : 'text-gray-500'">
                <i :class="uploadProgress.code === 100 ? 'fas fa-check-circle text-green-500' : 'far fa-circle'"></i> 代码 {{ Math.round(uploadProgress.code) }}%
              </div>
              <div class="text-center" :class="uploadProgress.images === 100 ? 'text-green-600 font-medium' : 'text-gray-500'">
                <i :class="uploadProgress.images === 100 ? 'fas fa-check-circle text-green-500' : 'far fa-circle'"></i> 图片 {{ Math.round(uploadProgress.images) }}%
              </div>
            </div>
          </div>

          <div class="flex justify-end space-x-2">
            <button type="button" class="btn-outline" @click="showUploadModal = false">取消</button>
            <button type="submit" class="btn-black" :disabled="uploading">
              {{ uploading ? '上传中...' : '提交' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 批量导入弹窗（老师用） -->
    <div v-if="showBatchModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="closeBatchModal">
      <div class="bg-white rounded-lg p-6 w-[900px] max-h-[90vh] overflow-y-auto">
        <h3 class="text-lg font-bold mb-2">批量导入历史作品</h3>
        <div class="mb-4 p-3 bg-blue-50 rounded border border-blue-100">
          <p class="text-sm text-blue-700 mb-2">一次性上传多个学生的作品文件，系统自动解析文件名识别关联关系。</p>
          <p class="text-xs text-blue-600">文件名格式规范：<span class="font-mono">班级_团队名_学生1-学生2.pptx</span></p>
          <p class="text-xs text-blue-600">例如：24计科1班_AI创新队_张三-李四.pptx</p>
        </div>

        <!-- 步骤1：选择文件 -->
        <div class="mb-4">
          <div class="flex items-center justify-between mb-2">
            <label class="block text-sm font-medium">步骤1：选择文件（可多选）</label>
            <button type="button" class="text-xs text-blue-600 hover:underline" @click="selectAllBatchFiles">
              全选 {{ batchFiles.length }} 个文件
            </button>
          </div>
          <div
            class="border-2 border-dashed rounded-lg p-8 text-center transition-all cursor-pointer"
            :class="batchDragging ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-blue-300'"
            @dragover.prevent="batchDragging = true"
            @dragleave="batchDragging = false"
            @drop.prevent="handleBatchDrop"
            @click="$refs.batchFileInput.click()"
          >
            <i class="fas fa-cloud-upload-alt text-gray-400 text-3xl mb-3"></i>
            <p class="text-gray-600 mb-2">拖拽文件到此处，或</p>
            <input
              type="file"
              ref="batchFileInput"
              multiple
              accept=".ppt,.pptx,.doc,.docx,.pdf,.zip,.rar,.7z"
              class="hidden"
              @change="handleBatchFilesChange"
            >
            <button type="button" class="text-blue-500 hover:underline">
              点击选择文件
            </button>
            <p class="text-xs text-gray-400 mt-3">支持多选，支持 ppt/pptx/doc/docx/pdf/zip/rar/7z 格式</p>
          </div>
          <p v-if="batchFiles.length > 0" class="text-xs text-green-600 mt-2">已选择 {{ batchFiles.length }} 个文件</p>
        </div>

        <!-- 解析后的作品列表 -->
        <div v-if="batchParsedWorks.length > 0" class="mb-4">
          <div class="flex items-center justify-between mb-2">
            <label class="block text-sm font-medium">步骤2：审核作品信息（已自动解析 {{ batchParsedWorks.length }} 个作品）</label>
            <span class="text-xs text-green-600">已识别</span>
          </div>
          <div class="border rounded max-h-[300px] overflow-y-auto">
            <table class="w-full text-sm">
              <thead class="bg-gray-50 sticky top-0">
                <tr>
                  <th class="px-3 py-2 text-left font-medium">文件名</th>
                  <th class="px-3 py-2 text-left font-medium">作品标题</th>
                  <th class="px-3 py-2 text-left font-medium">团队成员</th>
                  <th class="px-3 py-2 text-left font-medium">操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(work, idx) in batchParsedWorks" :key="idx" class="border-t">
                  <td class="px-3 py-2 text-gray-600 max-w-[150px] truncate" :title="work.fileName">{{ work.fileName }}</td>
                  <td class="px-3 py-2">
                    <input
                      v-model="work.title"
                      type="text"
                      class="w-full px-2 py-1 border rounded text-sm"
                      placeholder="作品标题"
                    >
                  </td>
                  <td class="px-3 py-2">
                    <input
                      v-model="work.teamMembers"
                      type="text"
                      class="w-full px-2 py-1 border rounded text-sm"
                      placeholder="团队成员"
                    >
                  </td>
                  <td class="px-3 py-2">
                    <button type="button" class="text-red-500 hover:text-red-700 text-xs" @click="removeBatchWork(idx)">
                      <i class="fas fa-trash"></i>
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- 步骤3：选择作品类型 -->
        <div v-if="batchParsedWorks.length > 0" class="mb-4">
          <label class="block text-sm font-medium mb-2">步骤3：设置作品类型</label>
          <select v-model="batchForm.category" class="w-full px-3 py-2 border rounded">
            <option value="NORMAL">一般资源</option>
            <option value="PRACTICE">实践创新</option>
            <option value="INTRO_A">导论A优秀作品</option>
          </select>
        </div>

        <div class="flex justify-end space-x-2">
          <button type="button" class="btn-outline" @click="closeBatchModal">取消</button>
          <button
            type="button"
            class="btn-black"
            :disabled="uploading || batchParsedWorks.length === 0"
            @click="handleBatchUpload"
          >
            {{ uploading ? '上传中...' : `上传 ${batchParsedWorks.length} 个作品` }}
          </button>
        </div>
      </div>
    </div>

    <!-- 下载排行弹窗 -->
    <div v-if="showRankingModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showRankingModal = false">
      <div class="bg-white rounded-lg p-6 w-[600px] max-h-[80vh] overflow-hidden flex flex-col">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold flex items-center">
            <i class="fas fa-trophy text-yellow-500 mr-2"></i>下载排行 TOP10
          </h3>
          <button @click="showRankingModal = false" class="text-gray-400 hover:text-gray-600">
            <i class="fas fa-times"></i>
          </button>
        </div>

        <div class="overflow-y-auto flex-1">
          <div class="space-y-3">
            <div v-for="(item, index) in downloadRanking" :key="item.id"
                 class="flex items-center p-3 rounded-lg border transition-colors cursor-pointer hover:bg-gray-50"
                 :class="index === 0 ? 'bg-yellow-50 border-yellow-200' : 'border-gray-100'"
                 @click="openPreviewModal(item)">
              <div class="w-10 h-10 rounded-full flex items-center justify-center font-bold mr-4 flex-shrink-0"
                   :class="index === 0 ? 'bg-yellow-400 text-white' :
                           index === 1 ? 'bg-gray-300 text-white' :
                           index === 2 ? 'bg-amber-500 text-white' :
                           'bg-gray-100 text-gray-500'">
                {{ index + 1 }}
              </div>
              <div class="flex-1 min-w-0">
                <p class="font-medium text-gray-800 truncate">{{ item.title }}</p>
                <p class="text-xs text-gray-500 truncate">{{ item.team_members || '未知团队' }}</p>
              </div>
              <div class="text-right ml-4 flex-shrink-0">
                <p class="text-xl font-bold text-blue-600">{{ item.download_count || 0 }}</p>
                <p class="text-xs text-gray-400">次下载</p>
              </div>
            </div>
            <div v-if="downloadRanking.length === 0" class="text-center py-12 text-gray-400">
              <i class="fas fa-trophy text-4xl mb-4"></i>
              <p>暂无排行数据</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 图片预览弹窗 -->
    <div v-if="showImageModal" class="fixed inset-0 bg-black bg-opacity-90 flex items-center justify-center z-50" @click.self="showImageModal = false">
      <button class="absolute top-4 right-4 text-white text-2xl" @click="showImageModal = false">
        <i class="fas fa-times"></i>
      </button>
      <img :src="previewImageUrl" class="max-w-[90vw] max-h-[90vh] object-contain" @click.stop>
    </div>

    <!-- 预览弹窗 -->
    <div v-if="showPreviewModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showPreviewModal = false">
      <div class="bg-white rounded-lg p-6 w-[900px] max-h-[85vh] overflow-hidden flex flex-col">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">{{ previewItem?.title }}</h3>
          <button class="text-gray-400 hover:text-gray-600" @click="showPreviewModal = false">
            <i class="fas fa-times"></i>
          </button>
        </div>

        <!-- PDF预览区域 -->
        <div v-if="previewItem?.file_url?.endsWith('.pdf') || previewItem?.file_type === 'pdf'" class="flex-1 overflow-hidden bg-gray-100 rounded border mb-4">
          <!-- PDF工具栏 -->
          <div class="flex items-center justify-between bg-white border-b px-4 py-2">
            <div class="text-sm text-gray-600">PDF 预览</div>
          </div>
          <!-- PDF iframe -->
          <iframe
            :src="getPreviewUrl(previewItem.file_url)"
            class="w-full"
            style="height: calc(85vh - 180px);"
            frameborder="0"
          ></iframe>
        </div>

        <!-- 加载中 -->
        <div v-else-if="previewLoading" class="flex-1 flex items-center justify-center bg-gray-50 rounded border mb-4">
          <div class="text-center text-gray-500">
            <i class="fas fa-spinner fa-spin text-3xl"></i>
            <p class="mt-3">加载预览中...</p>
          </div>
        </div>

        <!-- 不支持预览 -->
        <div v-else class="flex-1 flex items-center justify-center bg-gray-50 rounded border mb-4">
          <div class="text-center">
            <i class="fas fa-file-powerpoint text-5xl text-orange-400 mb-4"></i>
            <p class="text-gray-600 mb-2">该文件暂不支持在线预览</p>
            <p class="text-sm text-gray-400">请下载后查看</p>
          </div>
        </div>

        <!-- 操作按钮 -->
        <div class="flex justify-center space-x-4">
          <button v-if="previewItem?.is_downloadable" class="btn-black" @click="downloadFile(previewItem)">
            <i class="fas fa-download mr-2"></i>下载文件
          </button>
          <button v-else class="btn-outline">
            <i class="fas fa-lock mr-2 text-gray-400"></i>禁止下载
          </button>
        </div>
      </div>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, onMounted, inject, watch, computed } from 'vue'
import mammoth from 'mammoth'
import { useRouter } from 'vue-router'
import { resourceAPI, dashboardAPI, cosUpload, getCosConfig, initCos } from '@/api'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const router = useRouter()

const currentRole = inject('currentRole', ref('student'))
const currentClassId = inject('currentClassId', ref(1))
const availableClasses = inject('availableClasses', ref([]))
const showToast = inject('showToast', () => {})

const roleLower = computed(() => String(currentRole.value || '').toLowerCase())
const isStaff = computed(() => roleLower.value !== 'student')
const isAdmin = computed(() => roleLower.value === 'admin')
const isTeacher = computed(() => roleLower.value === 'teacher' || roleLower.value === 'admin')

// 顶层Tab: 学生作品 vs 我的备课
const topTab = ref('works')
const viewMode = ref('mine')  // 学生端默认只看自己的上传
const auditStatus = ref('')
const filterClassId = ref(0)  // 班级筛选
const teacherClasses = ref([])  // 教师班级列表

const showAuditStatus = computed(() => isStaff.value || viewMode.value === 'mine')

const loading = ref(false)
const uploading = ref(false)
const uploadProgress = ref({
  ppt: 0,
  doc: 0,
  video: 0,
  code: 0,
  images: 0,
  total: 0
})
const resources = ref([])
const filterCategory = ref('')
const searchKeyword = ref('')
const teacherKeyword = ref('')
const showUploadModal = ref(false)
const showPreviewModal = ref(false)
const previewItem = ref(null)
const currentPage = ref(1)
const totalPages = ref(1)
const selectedResource = ref(null)

// 预览相关状态
const previewLoading = ref(false)

function getPreviewUrl(url) {
  if (!url) return ''
  if (url.startsWith('/')) {
    return API_BASE_URL + url
  }
  return url
}

// 多文件相关状态
const worksSubTab = ref('intro')  // 学生作品内部Tab: intro | work

// 我的备课相关状态
const teachingLoading = ref(false)
const teachingSubmitting = ref(false)
const teachingDeleting = ref(false)
const teachingResources = ref([])
const teachingFilterType = ref('')
const teachingFilterStatus = ref('')
const teachingSearchKeyword = ref('')
const teachingCurrentPage = ref(1)
const teachingTotalPages = ref(1)
const teachingSelectedResource = ref(null)
const teachingSelectedIds = ref([])
const teachingEditingResource = ref(null)
const showTeachingUploadModal = ref(false)
const showTeachingDeleteModal = ref(false)
const teachingDeleteMode = ref('single')

const teachingSelectedIdSet = computed(() => new Set(teachingSelectedIds.value.map(v => Number(v))))
const teachingSelectedCount = computed(() => teachingSelectedIds.value.length)
const teachingAllPageSelected = computed(() => {
  if (!Array.isArray(teachingResources.value) || teachingResources.value.length === 0) return false
  return teachingResources.value.every(r => teachingSelectedIdSet.value.has(Number(r.id)))
})

const teachingUploadForm = ref({
  title: '',
  resource_type: 'SLIDE',
  description: '',
  file: null,
  publish_now: false
})
const showBatchModal = ref(false)
const showImageModal = ref(false)
const previewImageUrl = ref('')

// 下载排行相关
const downloadRanking = ref([])
const showRankingModal = ref(false)

// 标签相关
const availableTags = ref(['创新', '实用', '美观', '完整', '有亮点', '待改进', '优秀'])
const selectedTags = ref([])
const filterTag = ref('')

// 评论相关
const resourceComments = ref([])
const commentLoading = ref(false)
const commentContent = ref('')
const commentRating = ref(0)

// 上传表单（多文件）
const uploadForm = ref({
  title: '',
  team_members: '',
  description: '',
  category: 'NORMAL',
  pptFile: null,
  docFile: null,
  videoFile: null,
  imageFiles: [],
  codeFile: null
})

// 拖拽上传相关状态
const isDraggingOver = ref(null)
const batchDragging = ref(false)

// 批量导入相关变量
const batchFiles = ref([])
const batchParsedWorks = ref([])  // 解析后的作品列表
const batchForm = ref({
  category: 'INTRO_A'
})

const previewUrl = computed(() => {
  if (!selectedResource.value) return ''
  return buildPreviewUrl(selectedResource.value.id)
})

const docDocxPreviewUrl = computed(() => {
  if (!selectedResource.value) return ''
  return buildPreviewUrl(selectedResource.value.id, 'docx')
})

const docHtml = ref('')
const docLoading = ref(false)
const docError = ref(false)

watch(
  selectedResource,
  (item) => {
    docHtml.value = ''
    docLoading.value = false
    docError.value = false
    if (item?.file_type === 'docx') {
      loadWordPreview(previewUrl.value)
    }
    if (item?.file_type === 'doc') {
      loadWordPreview(docDocxPreviewUrl.value)
    }
  },
  { immediate: true }
)

// 加载资源列表
async function loadResources() {
  loading.value = true
  try {
    // 教师选择了特定班级或全部班级
    let classId = currentClassId.value
    if (isStaff.value && filterClassId.value > 0) {
      classId = filterClassId.value
    }

    const params = {
      class_id: classId,
      page: currentPage.value,
      page_size: 12
    }
    // 如果教师选择了"全部班级"(filterClassId为0)，则不传class_id，让后端返回所有班级的资源
    if (isStaff.value && filterClassId.value === 0) {
      delete params.class_id
    }
    if (filterCategory.value) {
      params.category = filterCategory.value
    }
    if (filterTag.value) {
      params.tag = filterTag.value
    }
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }
    if (isAdmin.value && teacherKeyword.value) {
      params.teacher_search = teacherKeyword.value
    }
    if (isStaff.value && auditStatus.value) {
      params.audit_status = auditStatus.value
    }
    if (!isStaff.value && viewMode.value === 'mine') {
      params.mine_only = true
    }

    const res = await resourceAPI.getList(params)
    resources.value = res || []
  } catch (error) {
    console.error('加载资源失败', error)
    resources.value = []
    showToast('资源加载失败', 'error')
  } finally {
    loading.value = false
  }
}

// 加载下载排行
async function loadDownloadRanking() {
  try {
    const params = { limit: 10 }
    if (currentClassId.value) {
      params.class_id = currentClassId.value
    }
    const res = await resourceAPI.getDownloadRanking(params)
    downloadRanking.value = res?.data || res || []
    showRankingModal.value = true
  } catch (error) {
    console.error('加载排行失败', error)
    showToast('加载排行失败', 'error')
  }
}

// 加载评论
async function loadResourceComments(resourceId) {
  commentLoading.value = true
  try {
    const res = await resourceAPI.getComments(resourceId)
    resourceComments.value = res?.data || res || []
  } catch (error) {
    console.error('加载评论失败', error)
    resourceComments.value = []
  } finally {
    commentLoading.value = false
  }
}

// 提交评论
async function submitComment(resourceId) {
  if (!commentContent.value.trim()) {
    showToast('请输入评论内容', 'error')
    return
  }
  try {
    await resourceAPI.createComment(resourceId, {
      content: commentContent.value,
      rating: commentRating.value
    })
    showToast('评论成功', 'success')
    commentContent.value = ''
    commentRating.value = 0
    await loadResourceComments(resourceId)
  } catch (error) {
    showToast('评论失败', 'error')
  }
}

// 删除评论
async function deleteComment(resourceId, commentId) {
  try {
    await resourceAPI.deleteComment(resourceId, commentId)
    showToast('删除成功', 'success')
    await loadResourceComments(resourceId)
  } catch (error) {
    showToast('删除失败', 'error')
  }
}

// 评分统计
function getRatingStats() {
  if (!resourceComments.value.length) return { avg: 0, count: 0 }
  const sum = resourceComments.value.reduce((acc, c) => acc + (c.rating || 0), 0)
  return {
    avg: (sum / resourceComments.value.length).toFixed(1),
    count: resourceComments.value.length
  }
}

function selectResource(item) {
  selectedResource.value = {
    ...item,
    file_type: getFileType(item.file_url)
  }
  // 加载评论
  resourceComments.value = []
  commentContent.value = ''
  commentRating.value = 0
  loadResourceComments(item.id)
}

function shareResource() {
  showToast('分享链接已复制到剪贴板', 'success')
}

// 筛选处理
function handleFilterChange() {
  currentPage.value = 1
  loadResources()
}

// 搜索处理（防抖）
let searchTimer = null
function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadResources()
  }, 500)
}

// 翻页
function changePage(page) {
  currentPage.value = page
  loadResources()
}

// 查看详情
function viewDetail(item) {
  selectedResource.value = item
}

// 下载文件
async function downloadFile(item) {
  try {
    // 调用下载接口（后端会累加计数）
    await resourceAPI.download(item.id)
    // 本地计数+1
    if (item.download_count !== undefined) {
      item.download_count++
    }
  } catch (error) {
    // 下载接口失败不影响实际下载
    console.warn('下载计数失败', error)
  }
  const url = buildDownloadUrl(item.id)
  window.open(url, '_blank')
}

// 预览文件
function previewFile(item) {
  previewItem.value = item
  showPreviewModal.value = true
}

// 打开预览弹窗
function openPreviewModal(item) {
  previewItem.value = item
  previewLoading.value = true
  showPreviewModal.value = true
  previewLoading.value = false
}

function buildDownloadUrl(resourceId) {
  const token = localStorage.getItem('token')
  const baseUrl = `/api/v1/resources/${resourceId}/download`
  return token ? `${baseUrl}?token=${encodeURIComponent(token)}` : baseUrl
}

function buildPreviewUrl(resourceId, format) {
  const token = localStorage.getItem('token')
  const baseUrl = `/api/v1/resources/${resourceId}/preview`
  const params = new URLSearchParams()
  if (token) params.set('token', token)
  if (format) params.set('format', format)
  const query = params.toString()
  return query ? `${baseUrl}?${query}` : baseUrl
}

function getFileType(fileUrl) {
  if (!fileUrl) return ''
  const cleanUrl = fileUrl.split('?')[0]
  const parts = cleanUrl.split('.')
  if (parts.length === 0) return ''
  return parts[parts.length - 1].toLowerCase()
}

async function loadWordPreview(url) {
  if (!url) return
  docLoading.value = true
  docError.value = false
  try {
    const res = await fetch(url)
    if (!res.ok) throw new Error('preview_failed')
    const buffer = await res.arrayBuffer()
    const result = await mammoth.convertToHtml(
      { arrayBuffer: buffer },
      {
        includeDefaultStyleMap: true,
        styleMap: [
          "p[style-name='Title'] => h1:fresh",
          "p[style-name='Subtitle'] => h2:fresh",
          "p[style-name='Heading 1'] => h1:fresh",
          "p[style-name='Heading 2'] => h2:fresh",
          "p[style-name='Heading 3'] => h3:fresh",
          "p[style-name='Heading 4'] => h4:fresh",
          "p[style-name='Heading 5'] => h5:fresh",
          "p[style-name='Heading 6'] => h6:fresh",
          "p[style-name='List Paragraph'] => p:fresh"
        ],
        ignoreEmptyParagraphs: true
      }
    )
    docHtml.value = result?.value || ''
  } catch {
    docHtml.value = ''
    docError.value = true
  } finally {
    docLoading.value = false
  }
}

// 处理多文件选择
function handleFileChange(e, type) {
  const files = e.target.files
  if (!files || files.length === 0) return

  if (type === 'images') {
    uploadForm.value.imageFiles = Array.from(files)
  } else if (type === 'ppt') {
    uploadForm.value.pptFile = files[0]
  } else if (type === 'doc') {
    uploadForm.value.docFile = files[0]
  } else if (type === 'video') {
    uploadForm.value.videoFile = files[0]
  } else if (type === 'code') {
    uploadForm.value.codeFile = files[0]
  }
}

// 拖拽悬停处理
function handleDragOver(e, type) {
  isDraggingOver.value = type
}

// 拖拽离开处理
function handleDragLeave() {
  isDraggingOver.value = null
}

// 拖拽放下处理
function handleDrop(e, type) {
  isDraggingOver.value = null
  const files = e.dataTransfer.files
  if (files.length === 0) return

  // 模拟 input change 事件
  const mockEvent = {
    target: {
      files: files,
      value: files[0]?.name || ''
    }
  }
  handleFileChange(mockEvent, type)
}

// 格式化文件大小
function formatFileSize(bytes) {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

// 多文件上传 - COS直传模式
async function handleMultiUpload() {
  if (!uploadForm.value.title) {
    showToast('请填写项目标题', 'error')
    return
  }
  if (!uploadForm.value.pptFile) {
    showToast('请上传PPT文件（必填）', 'error')
    return
  }

  // 重置进度
  uploadProgress.value = { ppt: 0, doc: 0, video: 0, code: 0, images: 0, total: 0 }
  uploading.value = true

  try {
    // 获取COS配置
    const cosConfig = await getCosConfig()
    const isCosEnabled = cosConfig && cosConfig.enabled

    if (!isCosEnabled) {
      showToast('COS未配置或不可用', 'error')
      uploading.value = false
      return
    }
    initCos(cosConfig)

    // 计算总文件数以用于进度计算
    const fileTypes = []
    if (uploadForm.value.pptFile) fileTypes.push('ppt')
    if (uploadForm.value.docFile) fileTypes.push('doc')
    if (uploadForm.value.videoFile) fileTypes.push('video')
    if (uploadForm.value.codeFile) fileTypes.push('code')
    if (uploadForm.value.imageFiles?.length > 0) fileTypes.push('images')
    const totalFiles = fileTypes.length

    // 上传文件到COS或本地
    const uploadFile = async (file, type) => {
      if (!file) return null
      const prefix = `resources/${currentClassId.value}/${Date.now()}/`
      const result = await cosUpload(cosConfig, file, prefix, (percent) => {
        uploadProgress.value[type] = percent
        // 计算总进度
        let completed = 0
        fileTypes.forEach(t => {
          completed += (uploadProgress.value[t] || 0) / 100
        })
        uploadProgress.value.total = (completed / totalFiles) * 100
      })
      uploadProgress.value[type] = 100
      // 重新计算总进度
      let completed = 0
      fileTypes.forEach(t => {
        completed += (uploadProgress.value[t] || 0) / 100
      })
      uploadProgress.value.total = (completed / totalFiles) * 100
      return result.url
    }

    // 上传各个文件（串行上传以便追踪进度）
    const pptUrl = await uploadFile(uploadForm.value.pptFile, 'ppt')
    const docUrl = await uploadFile(uploadForm.value.docFile, 'doc')
    const videoUrl = await uploadFile(uploadForm.value.videoFile, 'video')
    const codeUrl = await uploadFile(uploadForm.value.codeFile, 'code')

    // 处理图片
    let imageUrls = ''
    if (uploadForm.value.imageFiles?.length > 0) {
      const prefix = `resources/${currentClassId.value}/${Date.now()}/images/`
      const totalImages = uploadForm.value.imageFiles.length
      let uploadedImages = 0
      const imageUrlPromises = uploadForm.value.imageFiles.map(async (file) => {
        const result = await cosUpload(cosConfig, file, prefix, (percent) => {
          // 图片进度：当前图片进度 / 总图片数
          const currentImageProgress = (uploadedImages + percent / 100) / totalImages
          const otherFilesProgress = 4 / totalFiles // ppt, doc, video, code 已完成
          uploadProgress.value.images = percent
          uploadProgress.value.total = (otherFilesProgress + currentImageProgress) * 100
        })
        uploadedImages++
        return result.url
      })
      const imageUrlsList = (await Promise.all(imageUrlPromises)).filter(url => url)
      imageUrls = imageUrlsList.join(',')
      uploadProgress.value.images = 100
    }

    // 调用URL接口创建资源
    await resourceAPI.createByUrl({
      class_id: currentClassId.value,
      title: uploadForm.value.title,
      team_members: uploadForm.value.team_members || '',
      description: uploadForm.value.description || '',
      category: uploadForm.value.category,
      ppt_url: pptUrl,
      doc_url: docUrl,
      video_url: videoUrl,
      code_url: codeUrl,
      image_urls: imageUrls
    })

    showToast('上传成功，等待审核', 'success')
    showUploadModal.value = false
    resetUploadForm()
    loadResources()
  } catch (error) {
    console.error('上传失败', error)
    showToast('上传失败，请重试', 'error')
  } finally {
    uploading.value = false
    uploadProgress.value = { ppt: 0, doc: 0, video: 0, code: 0, images: 0, total: 0 }
  }
}

// 文件转Base64
function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result.split(',')[1])
    reader.onerror = reject
  })
}

// 重置上传表单
function resetUploadForm() {
  uploadForm.value = {
    title: '',
    team_members: '',
    description: '',
    category: 'NORMAL',
    pptFile: null,
    docFile: null,
    videoFile: null,
    imageFiles: [],
    codeFile: null
  }
  selectedTags.value = []
}

// 切换上传表单的标签选择
function toggleUploadTag(tag) {
  const idx = selectedTags.value.indexOf(tag)
  if (idx > -1) {
    selectedTags.value.splice(idx, 1)
  } else {
    selectedTags.value.push(tag)
  }
}

// 批量导入 - 选择文件

// 批量导入 - 选择文件
function handleBatchFilesChange(e) {
  const files = e.target.files
  if (!files || files.length === 0) return

  batchFiles.value = Array.from(files)

  // 自动解析文件名
  batchParsedWorks.value = batchFiles.value.map(file => {
    const parsed = parseFileName(file.name)
    return {
      file: file,
      fileName: file.name,
      title: parsed.title,
      teamMembers: parsed.teamMembers,
      category: batchForm.value.category
    }
  })
}

// 批量导入 - 拖拽放下
function handleBatchDrop(e) {
  batchDragging.value = false
  const files = e.dataTransfer.files
  if (files.length === 0) return

  // 模拟 input change 事件
  const mockEvent = {
    target: {
      files: files,
      value: files[0]?.name || ''
    }
  }
  handleBatchFilesChange(mockEvent)
}

// 解析文件名，提取作品信息
// 支持格式：班级_团队名_学生1-学生2.pptx 或 团队名_学生1-学生2.pptx
function parseFileName(fileName) {
  // 去掉扩展名
  const nameWithoutExt = fileName.replace(/\.(ppt|pptx|doc|docx|pdf|zip|rar|7z)$/i, '')

  // 按下划线分割
  const parts = nameWithoutExt.split('_')

  if (parts.length >= 2) {
    // 最后一部分是团队成员，其他是标题
    const teamMembers = parts[parts.length - 1].replace(/-/g, '、')
    const title = parts.slice(0, parts.length - 1).join('_')
    return { title, teamMembers }
  } else if (parts.length === 1) {
    // 只有一个部分，作为标题
    return { title: parts[0], teamMembers: '' }
  }

  return { title: fileName, teamMembers: '' }
}

// 全选文件
function selectAllBatchFiles() {
  // 触发文件选择
  const input = document.querySelector('input[type="file"][multiple]')
  if (input) {
    input.click()
  }
}

// 移除单个作品
function removeBatchWork(idx) {
  batchParsedWorks.value.splice(idx, 1)
  batchFiles.value.splice(idx, 1)
}

// 关闭批量导入弹窗并重置
function closeBatchModal() {
  showBatchModal.value = false
  batchFiles.value = []
  batchParsedWorks.value = []
}

// 批量上传作品
async function handleBatchUpload() {
  if (batchParsedWorks.value.length === 0) {
    showToast('请先选择要上传的文件', 'error')
    return
  }

  uploading.value = true
  let successCount = 0
  let failCount = 0

  try {
    const cosConfig = await getCosConfig()
    const isCosEnabled = cosConfig && cosConfig.enabled

    // 批量上传函数
    const uploadBatchFile = async (file, title) => {
      if (isCosEnabled) {
        initCos(cosConfig)
        const prefix = `resources/${currentClassId.value}/${Date.now()}/batch/`
        const result = await cosUpload(cosConfig, file, prefix)
        return result.url
      } else {
        const formData = new FormData()
        formData.append('file', file)
        formData.append('class_id', currentClassId.value)
        formData.append('title', title)
        const res = await resourceAPI.upload(formData)
        return res?.file_url || res?.url
      }
    }

    // 逐个上传文件
    for (const work of batchParsedWorks.value) {
      const ext = work.fileName.split('.').pop().toLowerCase()

      try {
        const url = await uploadBatchFile(work.file, work.title || work.fileName.replace(/\.[^.]+$/, ''))

        await resourceAPI.createByUrl({
          class_id: currentClassId.value,
          title: work.title || work.fileName.replace(/\.[^.]+$/, ''),
          team_members: work.teamMembers || '',
          category: batchForm.value.category,
          ppt_url: ['ppt', 'pptx'].includes(ext) ? url : null,
          doc_url: ['doc', 'docx', 'pdf'].includes(ext) ? url : (!['zip', 'rar', '7z'].includes(ext) ? url : null),
          code_url: ['zip', 'rar', '7z'].includes(ext) ? url : null
        })
        successCount++
      } catch (err) {
        console.error('上传失败:', work.fileName, err)
        failCount++
      }
    }

    if (successCount > 0) {
      showToast(`成功上传 ${successCount} 个作品${failCount > 0 ? `，${failCount} 个失败` : ''}`, failCount > 0 ? 'warning' : 'success')
    } else {
      showToast('上传失败', 'error')
    }

    // 重置并关闭
    batchParsedWorks.value = []
    batchFiles.value = []
    showBatchModal.value = false
    loadResources()
  } catch (error) {
    showToast('批量上传失败', 'error')
  } finally {
    uploading.value = false
  }
}

// 兼容旧的批量导入（JSON方式）
async function handleBatchImport() {
  if (!batchForm.value.jsonData) {
    showToast('请输入作品数据', 'error')
    return
  }

  try {
    JSON.parse(batchForm.value.jsonData)
  } catch (e) {
    showToast('JSON格式错误', 'error')
    return
  }

  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('class_id', currentClassId.value)
    formData.append('works_json', batchForm.value.jsonData)

    await resourceAPI.batchImport(formData)
    showToast('批量导入成功', 'success')
    showBatchModal.value = false
    loadResources()
  } catch (error) {
    showToast('批量导入失败', 'error')
  } finally {
    uploading.value = false
  }
}

// 检查是否有多个文件
function hasMultiFiles(item) {
  return item.ppt_url || item.doc_url || item.video_url || item.image_urls || item.code_url
}

// 获取PPT文件URL
function getPptFile(item) {
  return item.ppt_url || item.file_url
}

// 获取图片列表
function getImageList(item) {
  if (!item.image_urls) return []
  return item.image_urls.split(',').filter(url => url)
}

// 获取作品文件数量
function getWorkFileCount(item) {
  let count = 0
  if (item.video_url) count++
  if (item.image_urls) count += getImageList(item).length
  if (item.code_url) count++
  return count
}

// 构建文件URL
function buildFileUrl(filePath) {
  if (!filePath) return ''
  const value = String(filePath || '')
  if (/^https?:\/\//i.test(value)) return value
  if (value.startsWith('/')) return value
  return `/api/v1/resources/file?path=${encodeURIComponent(value)}`
}

// 通过URL下载文件
function downloadFileByUrl(url, type) {
  if (!url) return
  const fullUrl = buildFileUrl(url)
  window.open(fullUrl, '_blank')
}

// 图片加载错误处理
function handleImageError(e) {
  e.target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjE1MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjE1MCIgZmlsbD0iI2Y1ZjVmNSIvPjx0ZXh0IHg9IjEwMCIgeT0iNzUiIGZpbGw9IiM5Y2EzYWYiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCI+Tm8gSW1hZ2U8L3RleHQ+PC9zdmc+'
}

// 打开图片预览
function openImagePreview(url) {
  previewImageUrl.value = buildFileUrl(url)
  showImageModal.value = true
}

function getCategoryClass(category) {
  const classes = {
    'NORMAL': 'bg-blue-50 text-blue-600',
    'PRACTICE': 'bg-emerald-50 text-emerald-600',
    'INTRO_A': 'bg-purple-50 text-purple-600'
  }
  return classes[category] || 'bg-gray-50 text-gray-600'
}

function getCategoryLabel(category) {
  const labels = {
    'NORMAL': '一般资源',
    'PRACTICE': '实践创新',
    'INTRO_A': '导论A'
  }
  return labels[category] || category
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}月${date.getDate()}日`
}

function setViewMode(mode) {
  viewMode.value = mode
  selectedResource.value = null
  currentPage.value = 1
  loadResources()
}

function getAuditStatusLabel(status) {
  const map = { PENDING: '待审核', APPROVED: '已通过', REJECTED: '已驳回' }
  return map[status] || status
}

function getAuditStatusClass(status) {
  const map = {
    PENDING: 'bg-yellow-50 text-yellow-700',
    APPROVED: 'bg-green-50 text-green-700',
    REJECTED: 'bg-red-50 text-red-700'
  }
  return map[status] || 'bg-gray-50 text-gray-600'
}

function getAuditStatusTextClass(status) {
  const map = {
    PENDING: 'text-yellow-700',
    APPROVED: 'text-green-700',
    REJECTED: 'text-red-700'
  }
  return map[status] || 'text-gray-500'
}

onMounted(async () => {
  loadResources()
  // 教师加载班级列表
  if (isStaff.value) {
    try {
      const res = await dashboardAPI.getTeacherClasses()
      teacherClasses.value = res || []
    } catch (error) {
      console.error('加载班级列表失败', error)
    }
  }
})

watch(
  () => currentClassId.value,
  () => {
    selectedResource.value = null
    currentPage.value = 1
    loadResources()
  }
)

// ========== 我的备课相关函数 ==========

function switchTopTab(tab) {
  topTab.value = tab
  if (tab === 'works') {
    selectedResource.value = null
    currentPage.value = 1
    loadResources()
  } else if (tab === 'teaching') {
    teachingSelectedResource.value = null
    teachingCurrentPage.value = 1
    loadTeachingResources()
  }
}

// 加载我的备课资源
async function loadTeachingResources() {
  teachingLoading.value = true
  try {
    const params = {
      mine_only: true,
      page: teachingCurrentPage.value,
      page_size: 12,
      upload_mode: 'TEACHER'
    }
    if (teachingFilterType.value) {
      params.resource_type = teachingFilterType.value
    }
    if (teachingFilterStatus.value) {
      params.audit_status = teachingFilterStatus.value
    }
    if (teachingSearchKeyword.value) {
      params.search = teachingSearchKeyword.value
    }

    const res = await resourceAPI.getList(params)
    if (Array.isArray(res) && res.length > 0) {
      teachingResources.value = res
      teachingTotalPages.value = 1
    } else {
      teachingResources.value = []
      teachingTotalPages.value = 1
    }
  } catch (error) {
    console.error('加载备课资源失败', error)
    teachingResources.value = []
    showToast('备课资源加载失败', 'error')
  } finally {
    teachingLoading.value = false
  }
}

function selectTeachingResource(item) {
  teachingSelectedResource.value = item
}

function isTeachingSelected(id) {
  return teachingSelectedIdSet.value.has(Number(id))
}

function toggleTeachingSelectItem(id, checked) {
  const nextId = Number(id)
  const exists = teachingSelectedIdSet.value.has(nextId)
  if (checked) {
    if (!exists) teachingSelectedIds.value = [...teachingSelectedIds.value, nextId]
  } else {
    if (exists) teachingSelectedIds.value = teachingSelectedIds.value.filter(v => Number(v) !== nextId)
  }
}

function toggleTeachingSelectAllOnPage(checked) {
  const pageIds = (teachingResources.value || []).map(r => Number(r.id)).filter(Boolean)
  if (checked) {
    const merged = new Set([...teachingSelectedIdSet.value, ...pageIds])
    teachingSelectedIds.value = Array.from(merged)
  } else {
    const pageSet = new Set(pageIds)
    teachingSelectedIds.value = teachingSelectedIds.value.filter(v => !pageSet.has(Number(v)))
  }
}

function changeTeachingPage(page) {
  teachingCurrentPage.value = page
  loadTeachingResources()
}

let teachingSearchTimer = null
function handleTeachingSearch() {
  if (teachingSearchTimer) clearTimeout(teachingSearchTimer)
  teachingSearchTimer = setTimeout(() => {
    teachingCurrentPage.value = 1
    loadTeachingResources()
  }, 500)
}

function getTeachingAcceptTypes() {
  const type = teachingUploadForm.value.resource_type
  if (type === 'VIDEO') return 'video/*'
  if (type === 'SLIDE') return '.pdf,.ppt,.pptx'
  return '.pdf,.doc,.docx,.ppt,.pptx,.zip'
}

function getTeachingAcceptHint() {
  const type = teachingUploadForm.value.resource_type
  if (type === 'VIDEO') return '支持 mp4, webm, avi 格式'
  if (type === 'SLIDE') return '支持 PDF, PPT, PPTX 格式'
  return '支持 PDF, Word, PPT, 压缩包等格式'
}

function handleTeachingFileChange(e) {
  const files = e.target.files
  if (!files || files.length === 0) return
  teachingUploadForm.value.file = files[0]
}

async function handleTeachingSubmit() {
  if (!teachingUploadForm.value.title) {
    showToast('请填写资源标题', 'error')
    return
  }
  if (!teachingEditingResource.value && !teachingUploadForm.value.file) {
    showToast('请选择要上传的文件', 'error')
    return
  }

  teachingSubmitting.value = true
  try {
    const cosConfig = await getCosConfig()
    const isCosEnabled = cosConfig && cosConfig.enabled

    let fileUrl = null
    if (teachingUploadForm.value.file) {
      if (isCosEnabled) {
        const prefix = `resources/${currentClassId.value}/${Date.now()}/`
        const result = await cosUpload(cosConfig, teachingUploadForm.value.file, prefix)
        fileUrl = result.url
      } else {
        const formData = new FormData()
        formData.append('file', teachingUploadForm.value.file)
        formData.append('class_id', currentClassId.value)
        formData.append('title', teachingUploadForm.value.title)
        const res = await resourceAPI.uploadResource(formData)
        fileUrl = res?.file_url || res?.url
      }
    }

    const type = teachingUploadForm.value.resource_type
    await resourceAPI.createByUrl({
      class_id: currentClassId.value,
      title: teachingUploadForm.value.title,
      description: teachingUploadForm.value.description || '',
      resource_type: teachingUploadForm.value.resource_type,
      upload_mode: 'TEACHER',
      audit_status: teachingUploadForm.value.publish_now ? 'APPROVED' : 'DRAFT',
      ppt_url: type === 'SLIDE' ? fileUrl : null,
      doc_url: type !== 'SLIDE' && type !== 'VIDEO' ? fileUrl : null,
      video_url: type === 'VIDEO' ? fileUrl : null
    })

    showToast(teachingEditingResource.value ? '修改成功' : '上传成功', 'success')
    closeTeachingUploadModal()
    loadTeachingResources()
  } catch (error) {
    console.error('提交失败', error)
    showToast('提交失败，请重试', 'error')
  } finally {
    teachingSubmitting.value = false
  }
}

function closeTeachingUploadModal() {
  showTeachingUploadModal.value = false
  teachingEditingResource.value = null
  teachingUploadForm.value = {
    title: '',
    resource_type: 'SLIDE',
    description: '',
    file: null,
    publish_now: false
  }
}

function editTeachingResource() {
  teachingEditingResource.value = teachingSelectedResource.value
  teachingUploadForm.value = {
    title: teachingSelectedResource.value.title,
    resource_type: teachingSelectedResource.value.resource_type || 'SLIDE',
    description: teachingSelectedResource.value.description || '',
    file: null,
    publish_now: teachingSelectedResource.value.audit_status === 'APPROVED'
  }
  showTeachingUploadModal.value = true
}

function confirmTeachingDelete() {
  teachingDeleteMode.value = 'single'
  showTeachingDeleteModal.value = true
}

function confirmTeachingBatchDelete() {
  if (teachingSelectedCount.value <= 0) return
  teachingDeleteMode.value = 'batch'
  showTeachingDeleteModal.value = true
}

async function handleTeachingDeleteConfirm() {
  if (teachingDeleting.value) return
  teachingDeleting.value = true
  try {
    if (teachingDeleteMode.value === 'batch') {
      const ids = teachingSelectedIds.value.slice()
      if (ids.length === 0) {
        showTeachingDeleteModal.value = false
        return
      }

      const results = await Promise.all(
        ids.map(id =>
          resourceAPI
            .delete(id)
            .then(() => ({ id, ok: true }))
            .catch((error) => ({ id, ok: false, error }))
        )
      )

      const okCount = results.filter(r => r.ok).length
      const failCount = results.length - okCount

      if (okCount > 0) showToast(`已删除 ${okCount} 个资源`, 'success')
      if (failCount > 0) showToast(`有 ${failCount} 个资源删除失败`, 'error')

      const failedIds = results.filter(r => !r.ok).map(r => r.id)
      teachingSelectedIds.value = failedIds
      if (teachingSelectedResource.value && results.some(r => r.ok && Number(r.id) === Number(teachingSelectedResource.value.id))) {
        teachingSelectedResource.value = null
      }
      showTeachingDeleteModal.value = false
      await loadTeachingResources()
      return
    }

    if (!teachingSelectedResource.value) {
      showTeachingDeleteModal.value = false
      return
    }
    const id = Number(teachingSelectedResource.value.id)
    await resourceAPI.delete(id)
    showToast('删除成功', 'success')
    showTeachingDeleteModal.value = false
    teachingSelectedResource.value = null
    teachingSelectedIds.value = teachingSelectedIds.value.filter(v => Number(v) !== id)
    await loadTeachingResources()
  } catch (error) {
    console.error('删除失败', error)
    showToast('删除失败', 'error')
  } finally {
    teachingDeleting.value = false
  }
}

async function toggleTeachingPublish() {
  const newStatus = teachingSelectedResource.value.audit_status === 'APPROVED' ? 'DRAFT' : 'APPROVED'
  try {
    await resourceAPI.audit(teachingSelectedResource.value.id, {
      audit_status: newStatus
    })
    teachingSelectedResource.value.audit_status = newStatus
    showToast(newStatus === 'APPROVED' ? '已公布给学生' : '已取消公布', 'success')
    loadTeachingResources()
  } catch (error) {
    console.error('操作失败', error)
    showToast('操作失败', 'error')
  }
}

function downloadTeachingResource() {
  if (!teachingSelectedResource.value) return
  const resource = teachingSelectedResource.value

  if (resource.file_url || resource.ppt_url || resource.doc_url || resource.video_url) {
    const url = buildDownloadUrl(resource.id)
    window.open(url, '_blank')
  } else if (resource.image_urls) {
    const images = getImageList(resource)
    if (images.length > 0) {
      const url = buildFileUrl(images[0])
      const link = document.createElement('a')
      link.href = url
      link.download = ''
      link.target = '_blank'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
    }
  } else {
    const url = buildDownloadUrl(resource.id)
    window.open(url, '_blank')
  }
}

function openTeachingImagePreview(url) {
  previewImageUrl.value = buildFileUrl(url)
  showImageModal.value = true
}
</script>

<style scoped>
.resources-page {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

.docx-viewer {
  color: #1f2937;
  font-size: 14px;
  line-height: 1.75;
  font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
}

.docx-viewer :deep(h1) { font-size: 24px; margin: 12px 0; font-weight: 700; }
.docx-viewer :deep(h2) { font-size: 20px; margin: 10px 0; font-weight: 600; }
.docx-viewer :deep(h3) { font-size: 18px; margin: 8px 0; font-weight: 600; }
.docx-viewer :deep(h4) { font-size: 16px; margin: 6px 0; font-weight: 600; }
.docx-viewer :deep(h5) { font-size: 15px; margin: 6px 0; font-weight: 600; }
.docx-viewer :deep(h6) { font-size: 14px; margin: 6px 0; font-weight: 600; }
.docx-viewer :deep(p) { margin: 6px 0; }
.docx-viewer :deep(ul), .docx-viewer :deep(ol) { padding-left: 20px; margin: 6px 0; }
.docx-viewer :deep(table) { width: 100%; border-collapse: collapse; margin: 8px 0; }
.docx-viewer :deep(td), .docx-viewer :deep(th) { border: 1px solid #e5e7eb; padding: 6px 8px; }
.docx-viewer :deep(img) { max-width: 100%; height: auto; }

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(24px); }
  60% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 1; transform: translateY(0); }
}
</style>
