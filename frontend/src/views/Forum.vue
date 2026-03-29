<template>
  <div class="forum-page min-h-screen flex flex-col text-slate-800">
    <!-- 顶部导航 / 搜索栏区域 -->
    <header class="bg-white border-b border-slate-200 sticky top-0 z-50">
      <div class="max-w-[1400px] mx-auto px-6 h-20 flex items-center justify-between gap-8">
        <div class="flex items-center gap-4 flex-1">
          <div class="relative w-full max-w-xl">
            <i class="fas fa-search absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"></i>
            <input
              v-model="searchKeyword"
              type="text"
              placeholder="搜索帖子标题、关键词..."
              class="w-full pl-11 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all text-sm"
            >
          </div>
          <select v-model="filterStatus" class="px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium focus:outline-none cursor-pointer">
            <option value="">全部状态</option>
            <option value="APPROVED">精华帖子</option>
            <option value="PENDING">待审核</option>
          </select>
        </div>
        <button
          class="flex items-center gap-2 px-6 py-3 bg-slate-900 hover:bg-black text-white rounded-xl font-bold transition-all shadow-lg active:scale-95"
          @click="showPostModal = true"
        >
          <i class="fas fa-plus"></i>
          <span>发布帖子</span>
        </button>
      </div>
    </header>

    <main class="flex-grow max-w-[1400px] w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-8">

      <!-- 左侧：帖子列表 (占 8 列) -->
      <div class="lg:col-span-8 space-y-6">

        <!-- 发帖引导卡片 -->
        <div class="p-6 bg-white rounded-2xl border border-slate-200 flex items-center justify-between shadow-sm">
          <div class="flex items-center gap-5">
            <div class="w-12 h-12 bg-blue-50 text-blue-500 rounded-full flex items-center justify-center">
              <i class="far fa-lightbulb text-xl"></i>
            </div>
            <div>
              <h3 class="font-bold text-slate-900">有新的想法或问题？</h3>
              <p class="text-sm text-slate-400">发起讨论，与同学们一起交流学习心得</p>
            </div>
          </div>
          <button class="px-6 py-2.5 bg-slate-900 text-white rounded-lg font-bold hover:bg-black transition-all" @click="showPostModal = true">
            发起讨论
          </button>
        </div>

        <!-- 加载中 -->
        <div v-if="loading && posts.length === 0" class="p-12 bg-white rounded-2xl border border-slate-200 flex flex-col items-center">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mb-4"></div>
          <p class="text-sm text-slate-400">正在加载交流分享...</p>
        </div>

        <!-- 帖子列表 -->
        <article
          v-for="post in filteredPosts"
          :key="post.id"
          class="post-card p-8 bg-white rounded-2xl border border-slate-100 shadow-sm transition-all cursor-pointer"
          @click="viewPost(post)"
        >
          <div class="flex justify-between items-start mb-4">
            <h2 class="text-xl font-black text-slate-900 group-hover:text-blue-600">
              {{ post.title }}
              <span
                v-if="post.audit_status === 'PENDING'"
                class="ml-2 text-xs font-bold text-yellow-500 bg-yellow-50 px-2 py-1 rounded"
              >
                待审核
              </span>
            </h2>
            <span
              v-if="post.tags && post.tags.length > 0"
              class="text-xs font-bold px-2 py-1 rounded"
              :class="getTagClass(post.tags[0])"
            >
              {{ post.tags[0] }}
            </span>
          </div>
          <p class="text-slate-600 leading-relaxed mb-6 line-clamp-2">
            <template v-for="(part, i) in parseContent(post.content)" :key="i">
              <img v-if="part.type === 'sticker'" :src="part.url" class="inline-block w-10 h-10 object-cover rounded">
              <img v-else-if="part.type === 'emoji' && getEmojiUrl(part.name).startsWith('/')" :src="getEmojiUrl(part.name)" class="inline-block w-5 h-5 object-contain align-middle">
              <span v-else-if="part.type === 'emoji'" class="inline-block">{{ getEmojiUrl(part.name) }}</span>
              <span v-else class="whitespace-pre-wrap">{{ part.text }}</span>
            </template>
          </p>
          <div class="flex items-center justify-between pt-6 border-t border-slate-50">
            <div class="flex items-center gap-4 text-xs font-medium text-slate-400">
              <span class="flex items-center gap-1.5">
                <i class="far fa-user"></i> {{ post.author_name }}
              </span>
              <span class="flex items-center gap-1.5">
                <i class="far fa-calendar-alt"></i> {{ formatDate(post.created_at) }}
              </span>
              <!-- 教师审核按钮 -->
              <template v-if="currentRole === 'teacher' && post.audit_status === 'PENDING'">
                <button
                  class="px-3 py-1 text-xs bg-green-50 text-green-600 rounded hover:bg-green-100 ml-2"
                  @click.stop="auditPost(post.id, 'APPROVED')"
                >
                  通过
                </button>
                <button
                  class="px-3 py-1 text-xs bg-red-50 text-red-600 rounded hover:bg-red-100"
                  @click.stop="openRejectModal(post.id)"
                >
                  驳回
                </button>
              </template>
            </div>
            <div class="flex items-center gap-6">
              <span class="flex items-center gap-1.5 text-slate-400 text-sm">
                <i class="far fa-comment-dots"></i> {{ post.reply_count || 0 }} 回复
              </span>
              <span class="flex items-center gap-1.5 text-slate-400 text-sm">
                <i class="far fa-eye"></i> {{ post.view_count || 0 }} 浏览
              </span>
              <button
                class="flex items-center gap-1 text-slate-300 hover:text-red-500 transition-colors"
                @click.stop="toggleLike(post)"
              >
                <i :class="post.is_liked ? 'fas fa-heart text-red-500' : 'far fa-heart'"></i>
                <span class="text-sm">{{ post.like_count || 0 }}</span>
              </button>
              <!-- 删除按钮：学生删除自己的帖子，教师删除任意帖子 -->
              <button
                v-if="(currentRole === 'student' && post.author_id === getCurrentUserId()) || currentRole === 'teacher'"
                class="text-slate-300 hover:text-red-500 transition-colors ml-2"
                @click.stop="deletePost(post.id)"
              >
                <i class="far fa-trash-alt"></i>
              </button>
            </div>
          </div>
        </article>

        <!-- 空状态 -->
        <div v-if="filteredPosts.length === 0 && !loading" class="p-12 bg-white rounded-2xl border border-slate-200 flex flex-col items-center">
          <i class="fas fa-comments text-4xl text-slate-200 mb-4"></i>
          <p class="text-sm text-slate-400">暂无帖子，快来发布第一篇吧</p>
        </div>

        <!-- 没有更多 -->
        <div v-if="filteredPosts.length > 0" class="py-10 flex flex-col items-center justify-center text-slate-300">
          <div class="w-10 h-1 border-t-2 border-slate-100 mb-4"></div>
          <p class="text-sm font-medium">没有更多帖子了</p>
        </div>
      </div>

      <!-- 右侧：侧边栏 (占 4 列) -->
      <div class="lg:col-span-4 space-y-8 sticky top-36 self-start z-20">

        <!-- 热门话题 -->
        <section class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h3 class="text-lg font-black text-slate-900 mb-5 flex items-center justify-between">
            热门话题
            <i class="fas fa-fire text-orange-500 text-sm"></i>
          </h3>
          <div class="space-y-4">
            <div
              v-for="(topic, index) in hotTopics.slice(0, 3)"
              :key="index"
              class="sidebar-item group block p-3 rounded-xl transition-all cursor-pointer"
              @click="viewTopic(topic)"
            >
              <div class="flex justify-between items-start mb-1">
                <span class="font-bold text-slate-800 group-hover:text-blue-600">{{ topic.title }}</span>
                <span class="text-[10px] text-slate-400">{{ topic.reply_count || 0 }} 回复</span>
              </div>
              <p class="text-xs text-slate-400 flex justify-between">
                <span>{{ topic.author_name || '匿名' }}</span>
                <span>{{ topic.time || formatDate(topic.created_at) }}</span>
              </p>
            </div>
            <div v-if="hotTopics.length === 0" class="text-sm text-slate-400 text-center py-4">
              暂无热门话题
            </div>
          </div>
        </section>

        <!-- 活跃标签 -->
        <section class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h3 class="text-lg font-black text-slate-900 mb-5 flex items-center justify-between">
            活跃标签
            <i class="fas fa-tags text-blue-500 text-sm"></i>
          </h3>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="(tag, index) in tags.slice(0, 3)"
              :key="index"
              class="px-4 py-2 rounded-lg text-xs font-bold cursor-pointer transition-all hover:opacity-80"
              :class="[tagColors[tag]?.bg || 'bg-slate-100', tagColors[tag]?.text || 'text-slate-600']"
              @click="toggleTagFilter(tag)"
            >
              {{ tag }}
            </span>
          </div>
        </section>

        <!-- 话题标签 -->
        <section class="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h3 class="text-lg font-black text-slate-900 mb-5">话题标签</h3>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="tag in tags"
              :key="tag"
              class="tag-pill px-4 py-2 rounded-lg text-xs font-bold cursor-pointer transition-all"
              :class="tagFilter.includes(tag) ? 'bg-slate-900 text-white hover:bg-slate-900' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'"
              @click="toggleTagFilter(tag)"
            >
              {{ tag }}
            </span>
          </div>
        </section>
      </div>
    </main>

    <!-- 右下角悬浮按钮 -->
    <div class="fixed bottom-8 right-8 flex flex-col gap-3">
      <button
        class="w-12 h-12 bg-white border border-slate-200 shadow-xl rounded-full flex items-center justify-center text-slate-400 hover:text-blue-500 transition-all"
        @click="scrollToTop"
      >
        <i class="fas fa-chevron-up"></i>
      </button>
    </div>

    <!-- 帖子详情弹窗 -->
    <teleport to="body">
      <div
        v-if="showDetailModal"
        class="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
        @click.self="showDetailModal = false"
      >
        <div class="bg-white rounded-2xl p-8 w-[700px] max-h-[80vh] overflow-y-auto">
          <div class="flex items-center justify-between mb-6">
            <div class="flex items-center gap-3">
              <span
                v-if="selectedPost?.audit_status === 'PENDING'"
                class="px-2 py-1 text-xs font-bold text-yellow-500 bg-yellow-50 rounded"
              >
                待审核
              </span>
              <h3 class="text-xl font-black text-slate-900">{{ selectedPost?.title }}</h3>
            </div>
            <button class="text-slate-400 hover:text-slate-600 transition-colors" @click="showDetailModal = false">
              <i class="fas fa-times text-lg"></i>
            </button>
          </div>
          <div class="border-b border-slate-100 pb-6 mb-6">
            <p class="text-slate-600 leading-relaxed mb-4">
              <template v-for="(part, i) in parseContent(selectedPost?.content || '')" :key="i">
                <img v-if="part.type === 'sticker'" :src="part.url" class="inline-block w-12 h-12 object-cover rounded cursor-pointer hover:scale-110 transition-transform" @click="previewImage(part.url)">
                <img v-else-if="part.type === 'emoji' && getEmojiUrl(part.name).startsWith('/')" :src="getEmojiUrl(part.name)" class="inline-block w-6 h-6 object-contain align-middle cursor-pointer hover:scale-110 transition-transform" @click="previewImage(getEmojiUrl(part.name))">
                <span v-else-if="part.type === 'emoji'" class="inline-block">{{ getEmojiUrl(part.name) }}</span>
                <span v-else class="whitespace-pre-wrap">{{ part.text }}</span>
              </template>
            </p>
            <div class="flex items-center gap-4 text-xs text-slate-400">
              <span class="flex items-center gap-1">
                <i class="far fa-user"></i> {{ selectedPost?.author_name }}
              </span>
              <span class="flex items-center gap-1">
                <i class="far fa-calendar-alt"></i> {{ formatDate(selectedPost?.created_at) }}
              </span>
              <span class="flex items-center gap-1">
                <i class="far fa-eye"></i> {{ selectedPost?.view_count || 0 }} 浏览
              </span>
              <!-- 删除按钮 -->
              <button
                v-if="(currentRole === 'student' && selectedPost?.author_id === getCurrentUserId()) || currentRole === 'teacher'"
                class="flex items-center gap-1 text-red-400 hover:text-red-600 transition-colors"
                @click="deletePost(selectedPost?.id); showDetailModal = false"
              >
                <i class="far fa-trash-alt"></i> 删除
              </button>
            </div>
            <!-- 标签 -->
            <div v-if="selectedPost?.tags?.length" class="flex flex-wrap gap-2 mt-4">
              <span
                v-for="tag in selectedPost.tags"
                :key="tag"
                class="px-3 py-1 bg-slate-100 text-slate-600 rounded-lg text-xs font-medium"
              >
                {{ tag }}
              </span>
            </div>
          </div>

          <!-- 回复列表 -->
          <div class="space-y-4 mb-6">
            <h4 class="text-sm font-bold text-slate-700 flex items-center gap-2">
              <i class="far fa-comment-dots"></i>
              回复 ({{ selectedPost?.replies?.length || 0 }})
            </h4>
            <div
              v-for="reply in selectedPost?.replies"
              :key="reply.id"
              class="p-4 bg-slate-50 rounded-xl"
            >
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-700">{{ reply.author_name }}</span>
                <span class="text-xs text-slate-400">{{ formatDate(reply.created_at) }}</span>
              </div>
              <div class="text-sm text-slate-600 break-all">
                <template v-for="(part, i) in parseContent(reply.content)" :key="i">
                  <img v-if="part.type === 'sticker'" :src="part.url" class="inline-block w-12 h-12 object-cover rounded cursor-pointer hover:scale-110 transition-transform" @click="previewImage(part.url)">
                  <img v-else-if="part.type === 'emoji' && getEmojiUrl(part.name).startsWith('/')" :src="getEmojiUrl(part.name)" class="inline-block w-8 h-8 object-contain align-middle cursor-pointer hover:scale-110 transition-transform" @click="previewImage(getEmojiUrl(part.name))" @error="e => e.target.style.display='none'">
                  <span v-else-if="part.type === 'emoji'" class="inline-block">{{ getEmojiUrl(part.name) }}</span>
                  <span v-else class="whitespace-pre-wrap">{{ part.text }}</span>
                </template>
              </div>
            </div>
            <div v-if="!selectedPost?.replies?.length" class="text-sm text-slate-400 text-center py-4">
              暂无回复
            </div>
          </div>

          <!-- 回复框 -->
          <div class="flex gap-3">
            <div class="flex-1 relative">
              <input
                ref="replyInputRef"
                v-model="replyContent"
                type="text"
                placeholder="写下你的回复..."
                class="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all pr-12"
                @keyup.enter="submitReply"
              >
              <button
                class="emoji-btn-reply absolute right-3 top-1/2 -translate-y-1/2 w-8 h-8 flex items-center justify-center text-slate-400 hover:text-blue-500 transition-colors"
                @click="toggleEmojiPicker('reply')"
              >
                <i class="far fa-smile text-lg"></i>
              </button>
            </div>
            <button
              class="px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition-all"
              @click="submitReply"
            >
              回复
            </button>
          </div>

          <!-- 表情选择器 -->
          <div v-if="showReplyEmojiPicker" class="emoji-picker-reply mt-3 bg-white border border-slate-200 rounded-xl overflow-hidden">
            <!-- 主tab切换：emoji / 表情包 -->
            <div class="flex items-center border-b border-slate-100 px-2">
              <button
                class="px-4 py-2 text-sm font-medium transition-colors"
                :class="replyEmojiTab === 'emoji' ? 'text-blue-500 border-b-2 border-blue-500' : 'text-slate-400 hover:text-slate-600'"
                @click="replyEmojiTab = 'emoji'"
              >
                😃 表情
              </button>
              <button
                class="px-4 py-2 text-sm font-medium transition-colors"
                :class="replyEmojiTab === 'sticker' ? 'text-blue-500 border-b-2 border-blue-500' : 'text-slate-400 hover:text-slate-600'"
                @click="replyEmojiTab = 'sticker'"
              >
                🖼️ 表情包
              </button>
              <button
                class="ml-auto px-3 py-2 text-slate-400 hover:text-red-500 transition-colors"
                @click="deleteEmoji('reply')"
              >
                <i class="fas fa-backspace text-sm"></i>
              </button>
            </div>

            <!-- emoji表情网格 -->
            <div v-if="replyEmojiTab === 'emoji'" class="p-3 h-48 overflow-y-auto">
              <div class="grid grid-cols-9 gap-1">
                <div
                  v-for="emoji in localEmojis"
                  :key="emoji.id"
                  class="w-10 h-10 flex items-center justify-center bg-slate-50 rounded hover:bg-slate-100 cursor-pointer transition-colors"
                  :title="emoji.emojiDesc"
                  @click="insertEmoji('reply', emoji)"
                >
                  <img :src="emoji.url" class="max-w-full max-h-full object-contain" @error="handleEmojiError">
                </div>
              </div>
            </div>

            <!-- 表情包网格 -->
            <div v-if="replyEmojiTab === 'sticker'" class="p-3 h-48 overflow-y-auto">
              <!-- 表情包分组tab -->
              <div v-if="stickerPackages.length > 0" class="flex items-center border-b border-slate-100 px-2 mb-2 overflow-x-auto">
                <button
                  v-for="(pkg, index) in stickerPackages"
                  :key="pkg.id"
                  class="px-2 py-1 text-sm whitespace-nowrap transition-colors"
                  :class="currentStickerPackage === index ? 'text-blue-500' : 'text-slate-400 hover:text-slate-600'"
                  @click="currentStickerPackage = index"
                >
                  {{ pkg.icon }} {{ pkg.name }}
                </button>
              </div>
              <div class="grid grid-cols-6 gap-2">
                <div
                  v-for="sticker in currentStickerList"
                  :key="sticker.id"
                  class="w-14 h-14 flex items-center justify-center bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100 transition-colors"
                  @click="insertSticker('reply', sticker)"
                >
                  <img :src="sticker.url" class="max-w-full max-h-full object-contain" @error="handleStickerError">
                </div>
                <!-- 添加新表情包按钮 -->
                <div
                  class="w-14 h-14 flex items-center justify-center bg-slate-50 rounded-lg cursor-pointer hover:bg-blue-50 hover:text-blue-500 transition-colors text-slate-400 text-2xl"
                  @click="showStickerUpload = true"
                >
                  <i class="fas fa-plus"></i>
                </div>
              </div>
              <div v-if="stickerPackages.length === 0" class="text-center py-8">
                <p class="text-sm text-slate-400 mb-2">暂无表情包</p>
                <button
                  class="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm hover:bg-blue-600 transition-colors"
                  @click="showStickerUpload = true"
                >
                  上传表情包
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </teleport>

    <!-- 发布帖子弹窗 -->
    <teleport to="body">
      <div
        v-if="showPostModal"
        class="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
        @click.self="showPostModal = false"
      >
        <div class="bg-white rounded-2xl p-8 w-[600px]">
          <div class="flex items-center justify-between mb-6">
            <h3 class="text-xl font-black text-slate-900">发布帖子</h3>
            <button class="text-slate-400 hover:text-slate-600 transition-colors" @click="showPostModal = false">
              <i class="fas fa-times text-lg"></i>
            </button>
          </div>
          <form @submit.prevent="handlePost">
            <div class="mb-5">
              <label class="block text-sm font-bold text-slate-700 mb-2">标题</label>
              <input
                v-model="postForm.title"
                type="text"
                class="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                placeholder="请输入帖子标题"
                required
              >
            </div>
            <div class="mb-5">
              <label class="block text-sm font-bold text-slate-700 mb-2">内容</label>
              <div class="relative">
                <textarea
                  v-model="postForm.content"
                  class="w-full px-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all resize-none pr-12"
                  rows="6"
                  placeholder="请输入帖子内容"
                  required
                ></textarea>
                <button
                  type="button"
                  class="emoji-btn-post absolute right-3 top-3 w-8 h-8 flex items-center justify-center text-slate-400 hover:text-blue-500 transition-colors"
                  @click="toggleEmojiPicker('post')"
                >
                  <i class="far fa-smile text-lg"></i>
                </button>
              </div>
            </div>

            <!-- 表情选择器 -->
            <div v-if="showPostEmojiPicker" class="emoji-picker-post mb-5 bg-white border border-slate-200 rounded-xl overflow-hidden">
              <!-- 主tab切换：emoji / 表情包 -->
              <div class="flex items-center border-b border-slate-100 px-2">
                <button
                  class="px-4 py-2 text-sm font-medium transition-colors"
                  :class="postEmojiTab === 'emoji' ? 'text-blue-500 border-b-2 border-blue-500' : 'text-slate-400 hover:text-slate-600'"
                  @click="postEmojiTab = 'emoji'"
                >
                  😃 表情
                </button>
                <button
                  class="px-4 py-2 text-sm font-medium transition-colors"
                  :class="postEmojiTab === 'sticker' ? 'text-blue-500 border-b-2 border-blue-500' : 'text-slate-400 hover:text-slate-600'"
                  @click="postEmojiTab = 'sticker'"
                >
                  🖼️ 表情包
                </button>
                <button
                  type="button"
                  class="ml-auto px-3 py-2 text-slate-400 hover:text-red-500 transition-colors"
                  @click="deleteEmoji('post')"
                >
                  <i class="fas fa-backspace text-sm"></i>
                </button>
              </div>

              <!-- emoji表情网格 -->
              <div v-if="postEmojiTab === 'emoji'" class="p-3 h-48 overflow-y-auto">
                <div class="grid grid-cols-9 gap-1">
                  <div
                    v-for="emoji in localEmojis"
                    :key="emoji.id"
                    class="w-10 h-10 flex items-center justify-center bg-slate-50 rounded hover:bg-slate-100 cursor-pointer transition-colors"
                    :title="emoji.emojiDesc"
                    @click="insertEmoji('post', emoji)"
                  >
                    <img :src="emoji.url" class="max-w-full max-h-full object-contain" @error="handleEmojiError">
                  </div>
                </div>
              </div>

              <!-- 表情包网格 -->
              <div v-if="postEmojiTab === 'sticker'" class="p-3 h-48 overflow-y-auto">
                <!-- 表情包分组tab -->
                <div v-if="stickerPackages.length > 0" class="flex items-center border-b border-slate-100 px-2 mb-2 overflow-x-auto">
                  <button
                    v-for="(pkg, index) in stickerPackages"
                    :key="pkg.id"
                    class="px-2 py-1 text-sm whitespace-nowrap transition-colors"
                    :class="currentStickerPackagePost === index ? 'text-blue-500' : 'text-slate-400 hover:text-slate-600'"
                    @click="currentStickerPackagePost = index"
                  >
                    {{ pkg.icon }} {{ pkg.name }}
                  </button>
                </div>
                <div class="grid grid-cols-6 gap-2">
                  <div
                    v-for="sticker in currentStickerListPost"
                    :key="sticker.id"
                    class="w-14 h-14 flex items-center justify-center bg-slate-50 rounded-lg cursor-pointer hover:bg-slate-100 transition-colors"
                    @click="insertSticker('post', sticker)"
                  >
                    <img :src="sticker.url" class="max-w-full max-h-full object-contain" @error="handleStickerError">
                  </div>
                  <!-- 添加新表情包按钮 -->
                  <div
                    class="w-14 h-14 flex items-center justify-center bg-slate-50 rounded-lg cursor-pointer hover:bg-blue-50 hover:text-blue-500 transition-colors text-slate-400 text-2xl"
                    @click="showStickerUpload = true"
                  >
                    <i class="fas fa-plus"></i>
                  </div>
                </div>
                <div v-if="stickerPackages.length === 0" class="text-center py-8">
                  <p class="text-sm text-slate-400 mb-2">暂无表情包</p>
                  <button
                    class="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm hover:bg-blue-600 transition-colors"
                    @click="showStickerUpload = true"
                  >
                    上传表情包
                  </button>
                </div>
              </div>
            </div>
            <div class="mb-6">
              <label class="block text-sm font-bold text-slate-700 mb-2">标签</label>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="tag in tags"
                  :key="tag"
                  class="px-4 py-2 rounded-lg text-xs font-bold cursor-pointer transition-all"
                  :class="selectedTags.includes(tag) ? 'bg-blue-500 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'"
                  @click="toggleTag(tag)"
                >
                  {{ tag }}
                </span>
              </div>
            </div>
            <div class="flex justify-end gap-3">
              <button
                type="button"
                class="px-6 py-3 border border-slate-200 text-slate-600 rounded-xl font-bold hover:bg-slate-50 transition-all"
                @click="showPostModal = false; clearPostContent()"
              >
                取消
              </button>
              <button
                type="submit"
                class="px-6 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-black transition-all"
                :disabled="loading"
              >
                <i v-if="loading" class="fas fa-spinner fa-spin mr-2"></i>
                发布
              </button>
            </div>
          </form>
        </div>
      </div>
    </teleport>

    <!-- 驳回原因弹窗 -->
    <teleport to="body">
      <div
        v-if="showRejectModal"
        class="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
        @click.self="showRejectModal = false"
      >
        <div class="bg-white rounded-2xl p-6 w-[400px]">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-bold text-slate-900">驳回原因</h3>
            <button class="text-slate-400 hover:text-slate-600" @click="showRejectModal = false">
              <i class="fas fa-times"></i>
            </button>
          </div>
          <textarea
            v-model="rejectReason"
            class="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 resize-none"
            rows="4"
            placeholder="请输入驳回原因..."
          ></textarea>
          <div class="flex justify-end gap-2 mt-4">
            <button
              class="px-4 py-2 border border-slate-200 text-slate-600 rounded-lg text-sm hover:bg-slate-50"
              @click="showRejectModal = false"
            >
              取消
            </button>
            <button
              class="px-4 py-2 bg-red-500 text-white rounded-lg text-sm hover:bg-red-600"
              @click="confirmReject"
            >
              确认驳回
            </button>
          </div>
        </div>
      </div>
    </teleport>

    <!-- 图片预览弹窗 -->
    <teleport to="body">
      <div
        v-if="showImagePreview"
        class="fixed inset-0 bg-black/80 flex items-center justify-center z-[100] cursor-pointer"
        @click="showImagePreview = false"
      >
        <img :src="previewImageUrl" class="max-w-[90vw] max-h-[90vh] object-contain" @click.stop>
        <button
          class="absolute top-4 right-4 w-10 h-10 flex items-center justify-center bg-white/20 hover:bg-white/30 rounded-full text-white text-xl transition-colors"
          @click="showImagePreview = false"
        >
          <i class="fas fa-times"></i>
        </button>
      </div>
    </teleport>

    <!-- 表情包上传弹窗 -->
    <teleport to="body">
      <div
        v-if="showStickerUpload"
        class="fixed inset-0 bg-black/50 flex items-center justify-center z-[60]"
        @click.self="showStickerUpload = false"
      >
        <div class="bg-white rounded-2xl p-6 w-[400px]">
          <div class="flex items-center justify-between mb-4">
            <h3 class="text-lg font-bold text-slate-900">上传表情包</h3>
            <button class="text-slate-400 hover:text-slate-600" @click="showStickerUpload = false">
              <i class="fas fa-times"></i>
            </button>
          </div>

          <!-- 上传图片 -->
          <div class="mb-4">
            <label class="block text-sm font-medium text-slate-700 mb-2">选择图片</label>
            <div
              class="border-2 border-dashed border-slate-200 rounded-lg p-6 text-center cursor-pointer hover:border-blue-400 transition-colors"
              @click="triggerFileInput"
              @dragover.prevent="isDragging = true"
              @dragleave="isDragging = false"
              @drop.prevent="handleDrop"
              :class="{ 'border-blue-400 bg-blue-50': isDragging }"
            >
              <input
                ref="fileInputRef"
                type="file"
                accept="image/*"
                multiple
                class="hidden"
                @change="handleFileSelect"
              >
              <div v-if="uploadingStickers.length === 0">
                <i class="fas fa-cloud-upload-alt text-3xl text-slate-300 mb-2"></i>
                <p class="text-sm text-slate-400">点击或拖拽上传图片</p>
                <p class="text-xs text-slate-300 mt-1">支持 PNG、JPG、GIF 格式</p>
              </div>
              <!-- 已选择预览 -->
              <div v-else class="flex flex-wrap gap-2 justify-center">
                <div
                  v-for="(file, index) in uploadingStickers"
                  :key="index"
                  class="relative w-16 h-16"
                >
                  <img :src="file.preview" class="w-full h-full object-cover rounded">
                  <button
                    class="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white rounded-full text-xs"
                    @click.stop="removeSticker(index)"
                  >
                    <i class="fas fa-times"></i>
                  </button>
                </div>
              </div>
            </div>
          </div>

          <div class="flex justify-end gap-2">
            <button
              class="px-4 py-2 border border-slate-200 text-slate-600 rounded-lg text-sm hover:bg-slate-50"
              @click="showStickerUpload = false"
            >
              取消
            </button>
            <button
              class="px-4 py-2 bg-blue-500 text-white rounded-lg text-sm hover:bg-blue-600 disabled:opacity-50"
              :disabled="uploadingStickers.length === 0 || uploading"
              @click="uploadStickers"
            >
              <i v-if="uploading" class="fas fa-spinner fa-spin mr-1"></i>
              上传
            </button>
          </div>
        </div>
      </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, inject, watch } from 'vue'
import { useSocket, SocketEvents } from '@/utils/socket'
import { forumAPI } from '@/api'
import { cosUpload, getCosConfig } from '@/api'

const { connect, joinClass, on, off } = useSocket()

const currentRole = inject('currentRole', ref('student'))
const currentClassId = inject('currentClassId', ref(1))
const showToast = inject('showToast', () => {})

const searchKeyword = ref('')
const filterStatus = ref('')
const showPostModal = ref(false)
const showDetailModal = ref(false)
const selectedPost = ref(null)
const replyInputRef = ref(null)
const showRejectModal = ref(false)
const rejectReason = ref('')
const pendingRejectId = ref(null)

// 图片预览
const showImagePreview = ref(false)
const previewImageUrl = ref('')

// 表情选择器相关
const showReplyEmojiPicker = ref(false)
const showPostEmojiPicker = ref(false)

// 表情包相关
const stickerPackages = ref([])
const currentStickerPackage = ref(0)
const currentStickerPackagePost = ref(0)
const replyEmojiTab = ref('emoji')
const postEmojiTab = ref('emoji')
const showStickerUpload = ref(false)
const uploadingStickers = ref([])
const uploading = ref(false)
const fileInputRef = ref(null)
const isDragging = ref(false)

// 本地表情数据（优先从缓存加载，确保首次渲染就能用）
const cachedEmojis = localStorage.getItem('forum_emojis')
const localEmojis = ref(cachedEmojis ? JSON.parse(cachedEmojis) : [])

const replyContent = ref('')
const replyStickerUrls = ref([])
const postStickerUrls = ref([])
const selectedTags = ref([])
const loading = ref(false)
const tagFilter = ref([])

const posts = ref([])

const postForm = ref({
  title: '',
  content: '',
  tags: []
})

const hotTopics = ref([])
const activeUsers = ref([])

const activeUsersFiltered = computed(() => {
  return activeUsers.value.filter(u => (u.posts > 0 || u.replies > 0)).slice(0, 3)
})

// 当前表情包列表
const currentStickerList = computed(() => {
  if (stickerPackages.value.length === 0) return []
  const pkg = stickerPackages.value[currentStickerPackage.value]
  return pkg?.stickers || []
})

const currentStickerListPost = computed(() => {
  if (stickerPackages.value.length === 0) return []
  const pkg = stickerPackages.value[currentStickerPackagePost.value]
  return pkg?.stickers || []
})

const tags = ref(['课程讨论', '项目分享', '技术求助', '学习笔记', '答辩经验', '就业指导', '数据治理', '模型评估', '案例分析', '实践创新'])

const tagColors = {
  '课程讨论': { bg: 'bg-blue-50', text: 'text-blue-500' },
  '项目分享': { bg: 'bg-emerald-50', text: 'text-emerald-500' },
  '技术求助': { bg: 'bg-red-50', text: 'text-red-500' },
  '学习笔记': { bg: 'bg-purple-50', text: 'text-purple-500' },
  '答辩经验': { bg: 'bg-amber-50', text: 'text-amber-500' },
  '就业指导': { bg: 'bg-pink-50', text: 'text-pink-500' },
  '数据治理': { bg: 'bg-cyan-50', text: 'text-cyan-500' },
  '模型评估': { bg: 'bg-emerald-50', text: 'text-emerald-500' },
  '案例分析': { bg: 'bg-orange-50', text: 'text-orange-500' },
  '实践创新': { bg: 'bg-indigo-50', text: 'text-indigo-500' }
}

function getTagClass(tag) {
  return tagColors[tag] || { bg: 'bg-slate-50', text: 'text-slate-500' }
}

const filteredPosts = computed(() => {
  return posts.value.filter(post => {
    if (filterStatus.value && post.audit_status !== filterStatus.value) return false
    if (tagFilter.value.length > 0 && (!post.tags || !post.tags.some(t => tagFilter.value.includes(t)))) return false
    if (searchKeyword.value) {
      const kw = searchKeyword.value.toLowerCase()
      const titleMatch = post.title.toLowerCase().includes(kw)
      const contentMatch = post.content.toLowerCase().includes(kw)
      const tagMatch = post.tags && post.tags.some(t => t.toLowerCase().includes(kw))
      if (!titleMatch && !contentMatch && !tagMatch) return false
    }
    return true
  })
})

function filterByTag(tag) {
  if (searchKeyword.value === tag) {
    searchKeyword.value = ''
  } else {
    searchKeyword.value = tag
  }
}

function toggleTag(tag) {
  const index = selectedTags.value.indexOf(tag)
  if (index === -1) {
    selectedTags.value.push(tag)
  } else {
    selectedTags.value.splice(index, 1)
  }
}

function toggleTagFilter(tag) {
  const idx = tagFilter.value.indexOf(tag)
  if (idx === -1) {
    tagFilter.value.push(tag)
  } else {
    tagFilter.value.splice(idx, 1)
  }
}

async function viewTopic(topic) {
  if (topic?.id) {
    await viewPost({ id: topic.id })
    return
  }
  searchKeyword.value = topic.title || topic.name
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  const month = date.getMonth() + 1
  const day = date.getDate()
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  return `${month}月${day}日 ${hours}:${minutes}`
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 切换表情选择器
function toggleEmojiPicker(type) {
  if (type === 'reply') {
    showReplyEmojiPicker.value = !showReplyEmojiPicker.value
    showPostEmojiPicker.value = false
  } else {
    showPostEmojiPicker.value = !showPostEmojiPicker.value
    showReplyEmojiPicker.value = false
  }
}

// 插入表情
function insertEmoji(type, emoji) {
  if (type === 'reply') {
    replyContent.value += emoji.name || emoji.emoji
    showReplyEmojiPicker.value = false
  } else {
    postForm.value.content += emoji.name || emoji.emoji
  }
}

// 表情图片加载失败处理
function handleEmojiError(e) {
  e.target.style.display = 'none'
}

// 图片预览
function previewImage(url) {
  previewImageUrl.value = url
  showImagePreview.value = true
}

// 通过表情名称获取URL
function getEmojiUrl(name) {
  if (!name) return ''
  const emoji = localEmojis.value.find(e => e.name === name)
  if (emoji) {
    // 优先使用图片URL
    if (emoji.url && emoji.url.startsWith('/')) return emoji.url
    // 回退到emoji字符
    if (emoji.emoji) return emoji.emoji
  }
  // 最后的回退：从 name 提取 emoji 字符，如 "[害羞]" -> "害羞"
  const match = name.match(/\[([^\]]+)\]/)
  return match ? match[1] : name
}

// 删除表情（退格）
function deleteEmoji(type) {
  if (type === 'reply') {
    if (replyContent.value.length > 0) {
      replyContent.value = replyContent.value.slice(0, -1)
    }
  } else {
    if (postForm.value.content.length > 0) {
      postForm.value.content = postForm.value.content.slice(0, -1)
    }
  }
}

// 插入表情包图片
function insertSticker(type, sticker) {
  // 在输入框中用emoji图标占位，发送时存储完整URL
  const placeholder = '🖼️'
  if (type === 'reply') {
    replyContent.value += placeholder
    // 存储完整URL到隐藏字段
    if (!replyStickerUrls.value) replyStickerUrls.value = []
    replyStickerUrls.value.push(sticker.url)
    showReplyEmojiPicker.value = false
  } else {
    postForm.value.content += placeholder
    if (!postStickerUrls.value) postStickerUrls.value = []
    postStickerUrls.value.push(sticker.url)
  }
}

// 获取带真实图片URL的完整内容（用于发送）
function getFullContent(type) {
  let content = type === 'reply' ? replyContent.value : postForm.value.content
  const stickerUrls = type === 'reply' ? replyStickerUrls.value : postStickerUrls.value

  if (stickerUrls && stickerUrls.length > 0) {
    let stickerIndex = 0
    content = content.replace(/🖼️/g, () => {
      const url = stickerUrls[stickerIndex++] || ''
      // 始终包装在 [sticker:...] 中，parseContent 会正确解析
      return `[sticker:${url}]`
    })
  }

  return content
}

// 清除输入时也清除sticker URLs
function clearReplyContent() {
  replyContent.value = ''
  replyStickerUrls.value = []
}

function clearPostContent() {
  postForm.value.content = ''
  postStickerUrls.value = []
}

// 表情包图片加载失败处理
function handleStickerError(e) {
  e.target.style.display = 'none'
}

// 解析内容中的表情包
function parseContent(content) {
  if (!content) return []

  const parts = []
  // 匹配 [sticker:xxx] 标签和 [微笑] 这样的表情名称
  const emojiRegex = /\[sticker:([^\]]+)\]|\[([^\]]+)\]/g
  let lastIndex = 0
  let match

  while ((match = emojiRegex.exec(content)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: 'text', text: content.slice(lastIndex, match.index) })
    }

    // sticker 标签
    if (match[1]) {
      parts.push({ type: 'sticker', url: match[1] })
    }
    // 表情名称如 [微笑]，match[0] 包含完整括号如 "[微笑]"
    else if (match[2]) {
      parts.push({ type: 'emoji', name: match[0] })
    }
    lastIndex = emojiRegex.lastIndex
  }

  // 处理剩余部分
  if (lastIndex < content.length) {
    parts.push({ type: 'text', text: content.slice(lastIndex) })
  }

  return parts
}

// 触发文件选择
function triggerFileInput() {
  fileInputRef.value?.click()
}

// 处理文件选择
function handleFileSelect(e) {
  const files = Array.from(e.target.files)
  addStickerFiles(files)
}

// 处理拖拽
function handleDrop(e) {
  isDragging.value = false
  const files = Array.from(e.dataTransfer.files).filter(f => f.type.startsWith('image/'))
  addStickerFiles(files)
}

// 添加表情包文件
function addStickerFiles(files) {
  files.forEach(file => {
    const reader = new FileReader()
    reader.onload = (e) => {
      uploadingStickers.value.push({
        file,
        preview: e.target.result,
        name: file.name.replace(/\.[^.]+$/, '')
      })
    }
    reader.readAsDataURL(file)
  })
}

// 移除待上传的表情
function removeSticker(index) {
  uploadingStickers.value.splice(index, 1)
}

// 上传表情包
async function uploadStickers() {
  if (uploadingStickers.value.length === 0) return

  try {
    uploading.value = true

    // 确保有默认分组
    let packageId = stickerPackages.value[0]?.id
    if (!packageId) {
      const pkg = await forumAPI.createStickerPackage({
        name: '我的表情包',
        icon: '🖼️'
      })
      packageId = pkg.id
    }

    // 上传每个图片
    for (const sticker of uploadingStickers.value) {
      try {
        const cosCfg = await getCosConfig()
        if (cosCfg?.enabled) {
          const result = await cosUpload(cosCfg, sticker.file, 'stickers/')
          await forumAPI.addSticker({
            package_id: packageId,
            name: sticker.name,
            url: result.url
          })
        } else {
          // 没有COS配置时，使用base64（仅本地测试）
          await forumAPI.addSticker({
            package_id: packageId,
            name: sticker.name,
            url: sticker.preview
          })
        }
      } catch (err) {
        console.error('上传失败:', err)
      }
    }

    showToast('上传成功', 'success')
    showStickerUpload.value = false
    uploadingStickers.value = []

    // 刷新表情包列表
    await fetchStickerConfig()
  } catch (error) {
    console.error('上传表情包失败:', error)
    showToast('上传失败', 'error')
  } finally {
    uploading.value = false
  }
}

// 获取表情包配置
async function fetchStickerConfig() {
  try {
    const data = await forumAPI.getStickerConfig()
    stickerPackages.value = data.packages || []
    // 同步到LocalStorage
    localStorage.setItem('forum_sticker_config', JSON.stringify(data.packages || []))
  } catch (error) {
    // 静默失败，从LocalStorage读取缓存
    const cached = localStorage.getItem('forum_sticker_config')
    if (cached) {
      stickerPackages.value = JSON.parse(cached)
    }
  }
}

// 加载本地表情
async function fetchLocalEmojis() {
  try {
    const res = await fetch('/emoji/emojis.json')
    const data = await res.json()
    localEmojis.value = data
    localStorage.setItem('forum_emojis', JSON.stringify(data))
  } catch (error) {
    console.error('加载本地表情失败:', error)
  }
}

async function viewPost(post) {
  loading.value = true
  try {
    const data = await forumAPI.getPost(post.id)
    selectedPost.value = data
    showDetailModal.value = true
    // 增加浏览次数
    forumAPI.incrementView(post.id).then(res => {
      if (res.view_count !== undefined) {
        // 更新列表中的浏览数
        const idx = posts.value.findIndex(p => p.id === post.id)
        if (idx !== -1) {
          posts.value[idx].view_count = res.view_count
        }
        if (selectedPost.value) {
          selectedPost.value.view_count = res.view_count
        }
      }
    }).catch(err => console.error('更新浏览数失败:', err))
  } catch (error) {
    console.error('获取帖子详情失败:', error)
    showToast('获取帖子详情失败', 'error')
  } finally {
    loading.value = false
  }
}

async function auditPost(id, status, reason = null) {
  try {
    const res = await forumAPI.audit(id, status, reason)
    // 从列表中移除被驳回的帖子（学生视角）
    if (status === 'REJECTED') {
      posts.value = posts.value.filter(p => p.id !== id)
    }
    showToast(res.message || (status === 'APPROVED' ? '审核通过' : '已驳回'), 'success')
    // 如果是驳回且有理由，显示给用户
    if (status === 'REJECTED' && res.reject_reason) {
      showToast('驳回原因：' + res.reject_reason, 'warning')
    }
  } catch (error) {
    console.error('审核失败:', error)
    showToast(error.response?.data?.detail || '审核失败', 'error')
  }
}

async function deletePost(id) {
  if (!confirm('确定要删除这篇帖子吗？')) return
  try {
    await forumAPI.deletePost(id)
    posts.value = posts.value.filter(p => p.id !== id)
    showToast('帖子已删除', 'success')
  } catch (error) {
    console.error('删除失败:', error)
    showToast(error.response?.data?.detail || '删除失败', 'error')
  }
}

function openRejectModal(id) {
  pendingRejectId.value = id
  rejectReason.value = ''
  showRejectModal.value = true
}

function confirmReject() {
  if (!rejectReason.value.trim()) {
    showToast('请输入驳回原因', 'warning')
    return
  }
  auditPost(pendingRejectId.value, 'REJECTED', rejectReason.value)
  showRejectModal.value = false
  pendingRejectId.value = null
  rejectReason.value = ''
}

async function submitReply() {
  if (!replyContent.value.trim() || !selectedPost.value) return
  try {
    const content = getFullContent('reply')
    const data = await forumAPI.reply(selectedPost.value.id, { content })
    if (!selectedPost.value.replies) {
      selectedPost.value.replies = []
    }
    selectedPost.value.replies.push(data)
    selectedPost.value.reply_count = (selectedPost.value.reply_count || 0) + 1
    clearReplyContent()
    showToast('回复成功', 'success')
  } catch (error) {
    console.error('回复失败:', error)
    showToast('回复失败', 'error')
  }
}

async function handlePost() {
  if (!postForm.value.title.trim() || !postForm.value.content.trim()) {
    showToast('标题和内容不能为空', 'warning')
    return
  }
  try {
    loading.value = true
    const content = getFullContent('post')
    const data = await forumAPI.createPost({
      class_id: currentClassId.value,
      title: postForm.value.title,
      content: content,
      tags: selectedTags.value
    })
    // 前端不手动添加，等待 websocket 推送更新，避免重复
    showPostModal.value = false
    postForm.value = { title: '', content: '', tags: [] }
    selectedTags.value = []
    clearPostContent()
    showToast(currentRole.value === 'student' ? '帖子已提交，请等待教师审核' : '发帖成功', 'success')
  } catch (error) {
    console.error('发布帖子失败:', error)
    showToast(error.response?.data?.detail || '发布失败', 'error')
  } finally {
    loading.value = false
  }
}

function getCurrentUserId() {
  const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
  return userInfo.id || 0
}

async function toggleLike(post) {
  if (post.is_liking) return  // 防止重复点击
  post.is_liking = true
  try {
    if (post.is_liked) {
      const res = await forumAPI.unlike(post.id)
      post.is_liked = false
      post.like_count = res.like_count
    } else {
      const res = await forumAPI.like(post.id)
      post.is_liked = true
      post.like_count = res.like_count
    }
  } catch (e) {
    console.error('点赞操作失败', e)
  } finally {
    post.is_liking = false
  }
}

onMounted(async () => {
  initSocket()
  // 先加载表情，再获取帖子（确保渲染时表情已就绪）
  await fetchLocalEmojis()
  await Promise.all([fetchPosts(), fetchStickerConfig()])
  document.addEventListener('click', handleClickOutside)
})

onUnmounted(() => {
  cleanupSocket()
  document.removeEventListener('click', handleClickOutside)
})

// 点击外部关闭表情选择器
function handleClickOutside(e) {
  // 如果点击的不是表情选择器内的元素，则关闭
  if (!e.target.closest('.emoji-picker-reply') && !e.target.closest('[ref="replyInputRef"]') && !e.target.closest('.emoji-btn-reply')) {
    showReplyEmojiPicker.value = false
  }
  if (!e.target.closest('.emoji-picker-post') && !e.target.closest('.emoji-btn-post')) {
    showPostEmojiPicker.value = false
  }
}

watch(currentClassId, () => {
  fetchPosts()
})

async function fetchPosts() {
  loading.value = true
  try {
    const data = await forumAPI.getPosts({ class_id: currentClassId.value })
    posts.value = (data || []).map(p => ({ ...p, is_liked: p.is_liked ?? false, is_liking: false, view_count: p.view_count || 0, like_count: p.like_count || 0 }))

    fetchHotTopics()
    fetchActiveUsers()
  } catch (error) {
    console.error('获取帖子失败:', error)
  } finally {
    loading.value = false
  }
}

async function fetchHotTopics() {
  try {
    const data = await forumAPI.getHotTopics({ class_id: currentClassId.value })
    hotTopics.value = data || []
  } catch (error) {
    console.error('获取热门话题失败:', error)
  }
}

async function fetchActiveUsers() {
  try {
    const data = await forumAPI.getActiveUsers({ class_id: currentClassId.value })
    activeUsers.value = data || []
  } catch (error) {
    console.error('获取活跃用户榜失败:', error)
  }
}

function initSocket() {
  connect({ classId: currentClassId.value })
  joinClass(currentClassId.value)

  on(SocketEvents.NEW_POST, (data) => {
    console.log('[Forum] New post received:', data)
    const newPost = data.data
    // 检查是否已存在，避免重复添加
    if (posts.value.some(p => p.id === newPost.id)) {
      return
    }
    if (newPost.audit_status === 'APPROVED') {
      posts.value.unshift({
        ...newPost,
        reply_count: 0,
        replies: [],
        view_count: 0,
        is_liked: false
      })
      showToast('收到新帖子: ' + newPost.title, 'info')
    } else if (currentRole.value === 'teacher') {
      posts.value.unshift({
        ...newPost,
        reply_count: 0,
        replies: [],
        view_count: 0,
        is_liked: false
      })
      showToast('收到新帖子: ' + newPost.title + ' (待审核)', 'info')
    }
  })

  on(SocketEvents.NEW_REPLY, (data) => {
    console.log('[Forum] New reply received:', data)
    const replyData = data.data
    const post = posts.value.find(p => p.id === replyData.post_id)
    if (post) {
      // 检查是否已存在，避免重复添加
      if (post.replies?.some(r => r.id === replyData.id)) {
        return
      }
      if (!post.replies) post.replies = []
      post.replies.push({
        id: replyData.id,
        author_name: replyData.author_name,
        content: replyData.content,
        created_at: replyData.created_at
      })
      post.reply_count = (post.reply_count || 0) + 1
    }
  })

  on(SocketEvents.POST_AUDITED, (data) => {
    console.log('[Forum] Post audited:', data)
    const auditData = data.data
    const post = posts.value.find(p => p.id === auditData.post_id)
    if (post) {
      post.audit_status = auditData.status
      showToast(auditData.message, auditData.status === 'APPROVED' ? 'success' : 'warning')
    }
  })
}

function cleanupSocket() {
  off(SocketEvents.NEW_POST)
  off(SocketEvents.NEW_REPLY)
  off(SocketEvents.POST_AUDITED)
}
</script>

<style scoped>
.forum-page {
  background-color: #f8fafc;
  min-height: 100vh;
}

.post-card:hover {
  border-color: #3b82f6;
  transform: translateY(-2px);
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
}

.sidebar-item:hover {
  background-color: #f1f5f9;
}

.tag-pill:hover {
  background-color: #e2e8f0;
  color: #1e293b;
}

.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.sidebar-group {
  height: 720px;
  padding: 0;
  display: flex;
  flex-direction: column;
}

.sidebar-section {
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
}

.sidebar-section-body {
  margin-top: 16px;
  overflow: auto;
  flex: 1;
  min-height: 0;
}

.sidebar-divider {
  height: 1px;
  background: #f2f3f5;
  margin: 0 24px;
}

/* 滚动条美化 */
::-webkit-scrollbar {
  width: 6px;
}

::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 3px;
}

::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}

/* 表情选择器样式 */
.emoji-picker-reply,
.emoji-picker-post {
  animation: emojiSlideIn 0.2s ease-out;
}

@keyframes emojiSlideIn {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
