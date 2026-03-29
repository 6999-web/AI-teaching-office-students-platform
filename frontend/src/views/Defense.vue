<template>
  <div class="defense-wrapper">
    <!-- 顶部导航 -->
    <header class="bg-white border-b border-slate-200 sticky top-0 z-50 shadow-sm">
      <div class="max-w-[1800px] mx-auto px-8 h-16 flex items-center justify-between">
        <div class="flex items-center gap-6">
          <div class="bg-blue-600 p-2 rounded-lg">
            <i class="fas fa-desktop text-white"></i>
          </div>
          <div class="h-4 w-[1px] bg-slate-200 mx-2"></div>
          <span class="text-sm font-medium text-slate-500">在线答辩管理</span>
        </div>
        <div class="flex items-center gap-4">
          <button
            v-if="!isStaff"
            :class="[
              'flex items-center gap-2 px-5 py-2.5 rounded-xl transition-all shadow-md active:scale-95',
              selectedSchedule?.status === 'DRAFT'
                ? 'bg-green-600 hover:bg-green-700 text-white'
                : 'bg-slate-300 text-slate-500 cursor-not-allowed'
            ]"
            @click="selectedSchedule?.status === 'DRAFT' && openApplyModal()"
          >
            <i class="fas fa-user-plus text-sm"></i>
            <span class="font-bold">申请答辩</span>
          </button>
          <button
            v-if="selectedSchedule?.status === 'PUBLISHED' || selectedSchedule?.status === 'IN_PROGRESS'"
            class="flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl transition-all shadow-md active:scale-95"
            @click="openLiveControl"
          >
            <i class="fas fa-play-circle text-sm"></i>
            <span class="font-bold">实时会场</span>
          </button>
          <button
            v-if="isStaff"
            class="flex items-center gap-2 px-5 py-2.5 bg-white border border-slate-200 hover:border-blue-300 hover:text-blue-600 rounded-xl transition-all font-medium"
            @click="showCreateScheduleModal = true"
          >
            <i class="fas fa-plus"></i>
            <span>新建场次</span>
          </button>
        </div>
      </div>
    </header>

    <main class="flex-grow max-w-[1800px] w-full mx-auto p-8 flex flex-col gap-8">
      <!-- 顶部场次切换 -->
      <section class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div 
          v-for="s in schedules" 
          :key="s.id" 
          class="p-6 rounded-2xl shadow-lg cursor-pointer transition-all relative overflow-hidden group"
          :class="selectedSchedule?.id === s.id ? 'bg-white border-2 border-blue-600' : 'bg-white border border-slate-200 hover:border-blue-400 hover:shadow-md'"
          @click="selectSchedule(s)"
        >
          <div class="relative z-10">
            <div class="flex justify-between items-center mb-5">
              <span 
                class="px-2.5 py-1 rounded-md text-[10px] font-bold uppercase tracking-wider"
                :class="{
                  'bg-green-100 text-green-700': s.status === 'IN_PROGRESS',
                  'bg-blue-100 text-blue-700': s.status === 'PUBLISHED',
                  'bg-slate-100 text-slate-500': s.status === 'DRAFT',
                  'bg-gray-100 text-gray-500': s.status === 'FINISHED'
                }"
              >
                {{ getScheduleStatusText(s.status) }}
              </span>
              <div class="flex items-center gap-2">
                <button
                  v-if="isStaff"
                  @click.stop="openEditScheduleModal(s)"
                  class="p-1.5 text-slate-400 hover:text-blue-600 hover:bg-blue-50 rounded-md transition-all"
                  title="设置"
                >
                  <i class="fas fa-cog text-sm"></i>
                </button>
                <i v-if="selectedSchedule?.id === s.id" class="fas fa-check-circle text-blue-600 text-xl"></i>
              </div>
            </div>
            <h3 class="text-lg font-black text-slate-900 mb-4 truncate">{{ s.title }}</h3>
            <div class="grid grid-cols-2 gap-y-3 text-[13px] text-slate-500 font-medium">
              <div class="flex items-center gap-2">
                <i class="far fa-calendar-alt text-blue-400"></i>
                {{ s.defense_date || '未设置' }}
              </div>
              <div class="flex items-center gap-2">
                <i class="fas fa-users text-blue-400"></i>
                {{ s.team_count || 0 }} 组
              </div>
            </div>
          </div>
        </div>

        <!-- 创建新场次卡片 -->
        <div 
          v-if="isStaff"
          class="border-2 border-dashed border-slate-300 rounded-2xl flex flex-col items-center justify-center p-6 text-slate-400 hover:bg-white hover:border-blue-400 hover:text-blue-500 transition-all cursor-pointer group"
          @click="showCreateScheduleModal = true"
        >
          <i class="fas fa-plus mb-2 text-xl"></i>
          <span class="text-sm font-bold">创建新场次</span>
        </div>
      </section>

      <!-- 下半部分详情 -->
      <section v-if="selectedSchedule" class="flex-grow grid grid-cols-1 lg:grid-cols-12 gap-8 mb-4">
        <!-- 左侧：组别队列 (占 8 列) -->
        <div class="lg:col-span-8 flex flex-col gap-5">
          <div class="flex items-center justify-between">
            <div>
              <h2 class="text-2xl font-black text-slate-900">答辩组别队列</h2>
              <p class="text-slate-500 text-sm mt-1">管理答辩顺序与组别成员</p>
            </div>
            <div class="flex gap-2">
              <button 
                v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                class="px-4 py-2 text-sm font-bold text-blue-600 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
                @click="showImportModal = true"
              >
                批量导入
              </button>
              <button
                v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                class="px-4 py-2 text-sm font-bold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors"
                @click="showAddTeamModal = true"
              >
                <i class="fas fa-plus mr-1"></i>添加组别
              </button>
            </div>
          </div>

          <!-- 学生查看自己的申请状态（未分配队伍时显示） -->
          <div v-if="!isStaff && myApplication && !myTeam" class="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-xl">
            <div class="flex items-center justify-between cursor-pointer" @click="openMyApplicationDetail">
              <div>
                <h4 class="font-bold text-blue-900">我的申请</h4>
                <p class="text-sm text-blue-700 mt-1">
                  作品：{{ myApplication.work_title }}
                </p>
                <p class="text-xs text-blue-600 mt-1">
                  成员：{{ formatMembers(myApplication.members) }}
                </p>
              </div>
              <div class="flex items-center gap-2">
                <span
                  class="px-3 py-1 rounded-full text-xs font-bold"
                  :class="{
                    'bg-yellow-100 text-yellow-700': myApplication.status === 'PENDING',
                    'bg-green-100 text-green-700': myApplication.status === 'APPROVED',
                    'bg-red-100 text-red-700': myApplication.status === 'REJECTED'
                  }"
                >
                  {{ getApplicationStatusText(myApplication.status) }}
                </span>
                <i class="fas fa-chevron-right text-blue-400"></i>
              </div>
            </div>
            <div v-if="!isStaff && myApplication.status === 'REJECTED' && myApplication.rejection_reason" class="mt-2 p-2 bg-red-50 rounded text-sm text-red-600">
              驳回原因：{{ myApplication.rejection_reason }}
            </div>
            <!-- 操作按钮（仅学生可见） -->
            <div v-if="!isStaff && myApplication.status === 'PENDING'" class="mt-3 pt-3 border-t border-blue-200 flex gap-2">
              <button
                class="px-3 py-1.5 text-xs font-medium text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors"
                @click="openEditApplication"
              >
                <i class="fas fa-edit mr-1"></i>编辑
              </button>
              <button
                class="px-3 py-1.5 text-xs font-medium text-red-600 bg-red-50 hover:bg-red-100 rounded-lg transition-colors"
                @click="cancelMyApplication"
                :disabled="cancelingApplication"
              >
                <i class="fas fa-times mr-1"></i>{{ cancelingApplication ? '撤回中...' : '撤回申请' }}
              </button>
            </div>
          </div>

          <!-- 学生被分配到的队伍（申请已通过或老师分配） -->
          <div v-if="!isStaff && myTeam" class="mb-4 p-4 bg-green-50 border border-green-200 rounded-xl">
            <div class="flex items-center justify-between cursor-pointer" @click="openTeamDetail()">
              <div>
                <h4 class="font-bold text-green-900">我的队伍</h4>
                <p class="text-sm text-green-700 mt-1">
                  作品：{{ myTeam.work_title }}
                </p>
                <p class="text-xs text-green-600 mt-1">
                  队伍：第 {{ myTeam.team_number }} 组 | 答辩顺序：第 {{ myTeam.display_order }} 位
                </p>
              </div>
              <div class="flex items-center gap-2">
                <span class="px-3 py-1 rounded-full text-xs font-bold bg-green-100 text-green-700">
                  {{ getTeamStatusText(myTeam.status) }}
                </span>
                <i class="fas fa-chevron-right text-green-400"></i>
              </div>
            </div>
          </div>

          <div class="flex-grow space-y-4 overflow-y-auto pr-2 no-scrollbar">
            <!-- 无组别提示 -->
            <div v-if="teams.length === 0 && pendingApplicationsList.length === 0" class="text-center py-12 text-gray-400">
              <i class="fas fa-users text-4xl mb-3"></i>
              <p>暂无答辩组别</p>
            </div>

            <!-- 申请中的组别（黄色标记） -->
            <div v-if="pendingApplicationsList.length > 0" class="mb-4">
              <div class="text-xs font-bold text-slate-500 mb-2 flex items-center gap-2">
                <i class="fas fa-clock text-yellow-500"></i>
                待审批申请 ({{ pendingApplicationsList.length }})
              </div>
              <div
                v-for="app in pendingApplicationsList"
                :key="'app-' + app.id"
                class="p-4 rounded-xl border-2 border-yellow-200 bg-yellow-50 hover:border-yellow-300 transition-all cursor-pointer mb-2"
                @click="openApplicationDetail(app)"
              >
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-3">
                    <div class="w-10 h-10 rounded-lg bg-yellow-500 text-white flex items-center justify-center font-bold">
                      <i class="fas fa-hourglass-half"></i>
                    </div>
                    <div>
                      <h4 class="font-bold text-slate-800">{{ app.work_title }}</h4>
                      <p class="text-xs text-slate-500 mt-0.5">
                        申请人：{{ app.applicant_name }} | {{ formatMembers(app.members) }}
                      </p>
                    </div>
                  </div>
                  <span class="px-2 py-1 bg-yellow-100 text-yellow-700 rounded text-xs font-bold">
                    待审批
                  </span>
                </div>
              </div>
            </div>

            <!-- 已通过的组别卡片 -->
            <div
              v-for="(team, index) in teams"
              :key="team.id"
              class="draggable-item p-6 rounded-2xl shadow-md flex items-center justify-between group transition-all cursor-pointer"
              :class="session?.current_team_index === index && session?.stage !== 'FINISHED'
                ? 'active-session-card border border-blue-100 bg-gradient-to-r from-white to-blue-50'
                : 'bg-white border border-slate-200 hover:shadow-md hover:border-slate-300'"
              :style="session?.current_team_index === index && session?.stage !== 'FINISHED' ? 'border-left: 5px solid #2563eb;' : ''"
              @click="openTeamDetail(team)"
            >
              <div class="flex items-center gap-6">
                <div class="flex flex-col gap-1.5 text-slate-300 cursor-grab">
                  <i class="fas fa-grip-vertical"></i>
                  <i class="fas fa-grip-vertical"></i>
                </div>
                <div
                  class="w-14 h-14 rounded-xl flex flex-col items-center justify-center shadow-lg"
                  :class="session?.current_team_index === index && session?.stage !== 'FINISHED'
                    ? 'bg-blue-600 text-white shadow-blue-100'
                    : 'bg-slate-100 text-slate-500'"
                >
                  <span class="text-[9px] font-bold opacity-70 uppercase">Seq</span>
                  <span class="text-xl font-black italic">{{ String(index + 1).padStart(2, '0') }}</span>
                </div>
                <div>
                  <h4 class="text-lg font-bold text-slate-900 mb-1">{{ team.work_title }}</h4>
                  <div class="flex items-center gap-3 text-xs">
                    <span class="text-slate-500 font-medium">答辩人：{{ formatMembers(team.members) }}</span>
                    <span
                      v-if="selectedSchedule.status === 'IN_PROGRESS' && session?.current_team_index === index && session?.stage !== 'FINISHED'"
                      class="px-2 py-0.5 bg-blue-600 text-white rounded text-[10px] animate-pulse"
                    >
                      正在答辩
                    </span>
                    <span
                      v-else
                      class="px-2 py-0.5 rounded text-[10px]"
                      :class="{
                        'bg-slate-100 text-slate-500': team.status === 'PENDING',
                        'bg-blue-100 text-blue-600': team.status === 'PRESENTING',
                        'bg-yellow-100 text-yellow-600': team.status === 'SCORED',
                        'bg-green-100 text-green-600': team.status === 'FINISHED'
                      }"
                    >
                      {{ getTeamStatusText(team.status) }}
                    </span>
                    <span
                      class="px-2 py-0.5 rounded text-[10px]"
                      :class="{
                        'bg-green-100 text-green-600': team.ppt_submitted || team.ppt_url,
                        'bg-amber-100 text-amber-600': !team.ppt_submitted && !team.ppt_url
                      }"
                    >
                      {{ team.ppt_submitted || team.ppt_url ? '已提交材料' : '待提交材料' }}
                    </span>
                  </div>
                </div>
              </div>
              <div class="flex items-center gap-4">
                <div v-if="team.final_score !== null && team.final_score !== undefined && team.final_score > 0" class="text-xl font-black text-blue-600 mr-2">
                  {{ team.final_score.toFixed(1) }}分
                </div>
                <div class="flex flex-col gap-1 border-r border-slate-100 pr-4">
                  <button
                    title="上移"
                    class="control-btn w-8 h-8 flex items-center justify-center rounded-lg transition-all"
                    :class="isStaff && selectedSchedule.status === 'DRAFT' ? 'hover:bg-blue-50 hover:text-blue-600' : 'opacity-50 cursor-not-allowed'"
                    :disabled="!isStaff || selectedSchedule.status !== 'DRAFT' || team.display_order <= 1"
                    @click.stop="moveTeam(team.id, -1)"
                  >
                    <i class="fas fa-chevron-up text-xs"></i>
                  </button>
                  <button
                    title="下移"
                    class="control-btn w-8 h-8 flex items-center justify-center rounded-lg transition-all"
                    :class="isStaff && selectedSchedule.status === 'DRAFT' ? 'hover:bg-blue-50 hover:text-blue-600' : 'opacity-50 cursor-not-allowed'"
                    :disabled="!isStaff || selectedSchedule.status !== 'DRAFT' || team.display_order >= teams.length"
                    @click.stop="moveTeam(team.id, 1)"
                  >
                    <i class="fas fa-chevron-down text-xs"></i>
                  </button>
                </div>
                <button 
                  v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                  title="移除该组" 
                  class="delete-btn-subtle w-10 h-10 flex items-center justify-center rounded-xl transition-all"
                  @click.stop="deleteTeam(team.id)"
                >
                  <i class="far fa-trash-alt"></i>
                </button>
              </div>
            </div>

            <!-- 添加新组别 -->
            <div 
              v-if="isStaff && selectedSchedule.status === 'DRAFT'"
              class="p-8 border-2 border-dashed border-slate-200 rounded-2xl flex flex-col items-center justify-center text-slate-400 bg-slate-50/30 hover:bg-white hover:border-blue-200 hover:text-blue-400 transition-all cursor-pointer"
              @click="showAddTeamModal = true"
            >
              <i class="fas fa-plus-circle text-2xl mb-2 opacity-30"></i>
              <p class="text-sm font-bold">添加新组别</p>
            </div>
          </div>
        </div>

        <!-- 右侧：评委与配置 (占 4 列) -->
        <div class="lg:col-span-4 flex flex-col gap-6">
          <!-- 评委配置卡片 -->
          <div class="bg-white rounded-3xl shadow-sm border border-slate-200 p-8 flex flex-col min-h-[450px]">
            <div class="flex items-center justify-between mb-8">
              <h2 class="text-xl font-black text-slate-900 flex items-center gap-3">
                <i class="fas fa-id-card text-indigo-500"></i>
                评委席 ({{ juries.length }})
              </h2>
              <button 
                v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                class="px-3 py-1 bg-indigo-50 text-indigo-600 rounded-lg text-xs font-bold hover:bg-indigo-100"
                @click="showAddJuryModal = true"
              >
                + 添加评委
              </button>
            </div>
            
            <div class="space-y-4 flex-grow">
              <!-- 无评委提示 -->
              <div v-if="juries.length === 0" class="text-center py-8 text-gray-400">
                <i class="fas fa-star text-4xl mb-3"></i>
                <p>暂未配置评委</p>
              </div>

              <!-- 评委列表 -->
              <div 
                v-for="jury in juries" 
                :key="jury.id" 
                class="flex items-center gap-4 p-4 rounded-2xl bg-slate-50/50 border border-slate-100 group"
              >
                <div 
                  class="w-12 h-12 rounded-xl flex items-center justify-center text-white text-lg font-black"
                  :style="{ backgroundColor: stringToColor(jury.jury_name) }"
                >
                  {{ jury.jury_name?.charAt(0) || '未知' }}
                </div>
                <div class="flex-1">
                  <span class="font-bold text-slate-800">
                    {{ jury.jury_name }}
                    <span v-if="selectedSchedule?.host_user_id === jury.jury_user_id" class="ml-1 px-1.5 py-0.5 bg-blue-100 text-blue-600 text-[10px] rounded">主持</span>
                  </span>
                  <p class="text-[10px] text-slate-400 mt-1 uppercase font-bold tracking-tighter">
                    {{ selectedSchedule?.host_user_id === jury.jury_user_id ? 'Moderator' : 'Examiner' }}
                  </p>
                </div>
                <div class="flex items-center gap-1">
                  <button
                    v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                    title="移除评委"
                    class="w-8 h-8 flex items-center justify-center text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                    @click="deleteJury(jury.id)"
                  >
                    <i class="fas fa-user-minus text-xs"></i>
                  </button>
                </div>
              </div>
            </div>

            <!-- 底部操作区 -->
            <div class="mt-auto pt-8">
              <!-- 发布按钮 -->
              <button 
                v-if="isStaff && selectedSchedule.status === 'DRAFT'"
                class="w-full py-4 bg-indigo-600 text-white hover:bg-indigo-700 rounded-2xl transition-all font-black text-sm flex items-center justify-center gap-2 mb-4"
                :disabled="!canPublish"
                @click="publishSchedule"
              >
                <i class="fas fa-paper-plane"></i>
                发布答辩安排
              </button>
              <p v-if="isStaff && selectedSchedule.status === 'DRAFT' && !canPublish" class="text-xs text-gray-400 mt-2 text-center mb-4">
                需要至少1个组别才能发布
              </p>

              <div class="grid grid-cols-2 gap-3 mb-6">
                <button 
                  v-if="selectedSchedule.status === 'IN_PROGRESS'"
                  class="p-3 bg-slate-100 text-slate-600 rounded-xl font-bold text-xs hover:bg-slate-200 transition-all flex items-center justify-center gap-2"
                >
                  <i class="fas fa-pause"></i> 暂停
                </button>
                <button 
                  class="p-3 bg-slate-100 text-slate-600 rounded-xl font-bold text-xs hover:bg-slate-200 transition-all flex items-center justify-center gap-2"
                >
                  <i class="fas fa-download"></i> 导出
                </button>
              </div>

              <!-- 删除按钮 -->
              <button 
                v-if="canDelete"
                class="w-full py-4 bg-red-50 text-red-600 hover:bg-red-600 hover:text-white rounded-2xl transition-all font-black text-sm flex items-center justify-center gap-2 border border-red-100"
                @click="deleteSchedule"
              >
                <i class="fas fa-trash-alt"></i>
                终止并销毁安排
              </button>
              <div v-else-if="selectedSchedule" class="p-3 bg-gray-100 rounded-xl text-center text-sm text-gray-500">
                <i class="fas fa-lock mr-1"></i>
                只有创建者或管理员可删除
              </div>
            </div>
          </div>

          <!-- 统计面板 -->
          <div class="flex-grow bg-indigo-900 rounded-3xl p-8 text-white relative overflow-hidden flex flex-col justify-between shadow-xl shadow-indigo-200 min-h-[220px]">
            <i class="fas fa-shield-alt absolute right-4 bottom-4 text-7xl opacity-10"></i>
            <h4 class="text-xs font-bold opacity-60 uppercase tracking-widest">实时答辩概览</h4>
            <div class="space-y-4">
              <div class="flex justify-between items-end border-b border-white/10 pb-4">
                <div>
                  <span class="text-xs opacity-70 block mb-1">已完成进度</span>
                  <span class="text-4xl font-black italic">{{ completedProgress }}%</span>
                </div>
                <div class="text-right">
                  <span class="text-xs opacity-70 block mb-1">组别数量</span>
                  <span class="text-lg font-bold">{{ teams.length }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 未选择安排时的提示 -->
      <section v-else class="flex-grow flex flex-col items-center justify-center text-center py-16">
        <div class="w-24 h-24 bg-slate-100 rounded-full flex items-center justify-center mb-6">
          <i class="fas fa-clipboard-list text-5xl text-slate-300"></i>
        </div>
        <h3 class="text-xl font-bold text-slate-700 mb-2">请选择或创建一个答辩场次</h3>
        <p class="text-slate-400">从上方选择一个已有场次，或创建新的答辩安排</p>
        <button 
          v-if="isStaff"
          class="mt-6 px-6 py-3 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700 transition-all"
          @click="showCreateScheduleModal = true"
        >
          <i class="fas fa-plus mr-2"></i>创建新场次
        </button>
      </section>
    </main>

    <!-- 弹窗：创建答辩安排 -->
    <teleport to="body">
      <div v-if="showCreateScheduleModal" class="modal-overlay" @click.self="showCreateScheduleModal = false">
        <div class="modal-content">
          <h3 class="text-lg font-bold mb-4">创建答辩安排</h3>
          <form @submit.prevent="createSchedule">
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium mb-2">所属班级 <span class="text-red-500">*</span></label>
                <select v-model="scheduleForm.class_id" class="form-input" required>
                  <option :value="null" disabled>
                    {{ teacherClasses.length === 0 ? '暂无班级，请先在课程管理中添加班级' : '请选择班级' }}
                  </option>
                  <option v-for="cls in teacherClasses" :key="cls.id" :value="cls.id">
                    {{ cls.class_name || cls.name }}
                  </option>
                </select>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">答辩标题 <span class="text-red-500">*</span></label>
                <input v-model="scheduleForm.title" type="text" class="form-input" placeholder="例如：2026春季答辩" required>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">答辩日期 <span class="text-red-500">*</span></label>
                <input v-model="scheduleForm.defense_date" type="date" class="form-input" required>
              </div>
              <div class="grid grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium mb-2">开始时间</label>
                  <input v-model="scheduleForm.start_time" type="time" class="form-input">
                </div>
                <div>
                  <label class="block text-sm font-medium mb-2">结束时间</label>
                  <input v-model="scheduleForm.end_time" type="time" class="form-input">
                </div>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">答辩地点</label>
                <input v-model="scheduleForm.location" type="text" class="form-input" placeholder="教室">
              </div>
              <div class="grid grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium mb-2">路演时长(分钟)</label>
                  <input v-model.number="scheduleForm.presenting_time" type="number" class="form-input" min="1">
                </div>
                <div>
                  <label class="block text-sm font-medium mb-2">评分时长(分钟)</label>
                  <input v-model.number="scheduleForm.scoring_time" type="number" class="form-input" min="1">
                </div>
              </div>
              <div class="grid grid-cols-2 gap-4">
                <div class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <div>
                    <p class="text-sm font-medium text-slate-700">是否需要答辩环节</p>
                    <p class="text-xs text-slate-400">默认关闭</p>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer">
                    <input v-model="scheduleForm.needs_defense" type="checkbox" class="sr-only peer">
                    <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                  </label>
                </div>
                <div class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <div>
                    <p class="text-sm font-medium text-slate-700">是否需要路演环节</p>
                    <p class="text-xs text-slate-400">默认开启</p>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer">
                    <input v-model="scheduleForm.needs_roadshow" type="checkbox" class="sr-only peer">
                    <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                  </label>
                </div>
              </div>
              <div v-if="scheduleForm.needs_defense" class="mt-4">
                <label class="block text-sm font-medium mb-2">答辩时长(分钟)</label>
                <input v-model.number="scheduleForm.defense_time" type="number" class="form-input" min="1">
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">评分维度设置</label>
                <div class="space-y-2">
                  <div v-for="(dim, index) in scheduleForm.score_dimensions" :key="index" class="flex items-center gap-2">
                    <input v-if="index === 0" v-model="dim.name" type="text" class="form-input w-28 text-center" placeholder="总分">
                    <input v-else v-model="dim.name" type="text" class="form-input w-28" placeholder="维度名称，如：内容完整性">
                    <span v-if="index === 0" class="form-input w-20 bg-gray-100 text-center text-gray-700">{{ dim.weight }}%</span>
                    <input v-else v-model.number="dim.weight" type="number" class="form-input w-20" min="0" max="100" placeholder="占比%" @input="updateTotalWeight">
                    <button v-if="index > 0" type="button" @click="removeScoreDimension(index)" class="p-2 text-red-500 hover:bg-red-50 rounded">
                      <i class="fas fa-trash"></i>
                    </button>
                    <span v-else class="w-8"></span>
                  </div>
                  <div class="flex items-center justify-between">
                    <button type="button" @click="addScoreDimension" class="text-sm text-blue-600 hover:text-blue-700 font-medium">
                      <i class="fas fa-plus mr-1"></i>添加评分维度
                    </button>
                    <span class="text-sm" :class="scoreDimensionsTotal > 100 ? 'text-red-500' : 'text-slate-500'">
                      总占比：{{ scoreDimensionsTotal }}%
                    </span>
                  </div>
                  <p v-if="scoreDimensionsTotal > 100" class="text-sm text-red-500">警告：总占比不能超过100%</p>
                  <p v-else-if="scoreDimensionsTotal < 100 && scheduleForm.score_dimensions.length > 1" class="text-sm text-blue-500">提示：剩余 {{ 100 - scoreDimensionsTotal }}% 未分配</p>
                </div>
              </div>
            </div>
            <div class="flex justify-end gap-3 mt-6">
              <button type="button" class="btn-outline" @click="showCreateScheduleModal = false">取消</button>
              <button type="submit" class="btn-primary">创建</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 弹窗：编辑/查看答辩安排 -->
      <div v-if="showEditScheduleModal" class="modal-overlay" @click.self="showEditScheduleModal = false">
        <div class="modal-content">
          <h3 class="text-lg font-bold mb-4">{{ canEditSchedule(editingSchedule) ? '编辑' : '查看' }}答辩安排</h3>
          <div :class="{ 'pointer-events-none opacity-60': !canEditSchedule(editingSchedule) }">
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium mb-2">答辩标题 <span class="text-red-500">*</span></label>
                <input v-model="editingSchedule.title" type="text" class="form-input" placeholder="例如：2026春季答辩" required>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">答辩日期 <span class="text-red-500">*</span></label>
                <input v-model="editingSchedule.defense_date" type="date" class="form-input" required>
              </div>
              <div class="grid grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium mb-2">开始时间</label>
                  <input v-model="editingSchedule.start_time" type="time" class="form-input">
                </div>
                <div>
                  <label class="block text-sm font-medium mb-2">结束时间</label>
                  <input v-model="editingSchedule.end_time" type="time" class="form-input">
                </div>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">答辩地点</label>
                <input v-model="editingSchedule.location" type="text" class="form-input" placeholder="教室">
              </div>
              <div class="grid grid-cols-2 gap-4">
                <div>
                  <label class="block text-sm font-medium mb-2">路演时长(分钟)</label>
                  <input v-model.number="editingSchedule.presenting_time" type="number" class="form-input" min="1">
                </div>
                <div>
                  <label class="block text-sm font-medium mb-2">评分时长(分钟)</label>
                  <input v-model.number="editingSchedule.scoring_time" type="number" class="form-input" min="1">
                </div>
              </div>
              <div class="grid grid-cols-2 gap-4 mt-4">
                <div class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <div>
                    <p class="text-sm font-medium text-slate-700">是否需要答辩环节</p>
                    <p class="text-xs text-slate-400">默认关闭</p>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer">
                    <input v-model="editingSchedule.needs_defense" type="checkbox" class="sr-only peer">
                    <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                  </label>
                </div>
                <div class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <div>
                    <p class="text-sm font-medium text-slate-700">是否需要路演环节</p>
                    <p class="text-xs text-slate-400">默认开启</p>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer">
                    <input v-model="editingSchedule.needs_roadshow" type="checkbox" class="sr-only peer">
                    <div class="w-11 h-6 bg-slate-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                  </label>
                </div>
              </div>
              <div v-if="editingSchedule.needs_defense" class="mt-4">
                <label class="block text-sm font-medium mb-2">答辩时长(分钟)</label>
                <input v-model.number="editingSchedule.defense_time" type="number" class="form-input" min="1">
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">评分维度设置</label>
                <div class="space-y-2">
                  <div v-for="(dim, index) in editingSchedule.score_dimensions" :key="index" class="flex items-center gap-2">
                    <input v-if="index === 0" v-model="dim.name" type="text" class="form-input w-28 text-center" placeholder="总分">
                    <input v-else v-model="dim.name" type="text" class="form-input w-28" placeholder="维度名称，如：内容完整性">
                    <span v-if="index === 0" class="form-input w-20 bg-gray-100 text-center text-gray-700">{{ dim.weight }}%</span>
                    <input v-else v-model.number="dim.weight" type="number" class="form-input w-20" min="0" max="100" placeholder="占比%" @input="updateEditTotalWeight">
                    <button v-if="index > 0" type="button" @click="removeEditScoreDimension(index)" class="p-2 text-red-500 hover:bg-red-50 rounded">
                      <i class="fas fa-trash"></i>
                    </button>
                    <span v-else class="w-8"></span>
                  </div>
                  <div class="flex items-center justify-between">
                    <button type="button" @click="addEditScoreDimension" class="text-sm text-blue-600 hover:text-blue-700 font-medium">
                      <i class="fas fa-plus mr-1"></i>添加评分维度
                    </button>
                    <span class="text-sm" :class="editScoreDimensionsTotal > 100 ? 'text-red-500' : 'text-slate-500'">
                      总占比：{{ editScoreDimensionsTotal }}%
                    </span>
                  </div>
                  <p v-if="editScoreDimensionsTotal > 100" class="text-sm text-red-500">警告：总占比不能超过100%</p>
                  <p v-else-if="editScoreDimensionsTotal < 100 && editingSchedule.score_dimensions.length > 1" class="text-sm text-blue-500">提示：剩余 {{ 100 - editScoreDimensionsTotal }}% 未分配</p>
                </div>
              </div>
            </div>
          </div>
          <div class="flex justify-end gap-3 mt-6">
            <button type="button" class="btn-outline" @click="showEditScheduleModal = false">{{ canEditSchedule(editingSchedule) ? '取消' : '关闭' }}</button>
            <button v-if="canEditSchedule(editingSchedule)" type="button" class="btn-primary" @click="updateSchedule">保存</button>
          </div>
        </div>
      </div>

      <!-- 弹窗：添加组别 -->
      <div v-if="showAddTeamModal" class="modal-overlay" @click.self="showAddTeamModal = false">
        <div class="modal-content">
          <h3 class="text-lg font-bold mb-4">添加答辩组别</h3>
          <form @submit.prevent="addTeam">
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium mb-2">组号 <span class="text-red-500">*</span></label>
                <input v-model.number="teamForm.team_number" type="number" class="form-input" min="1" required>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">作品名称 <span class="text-red-500">*</span></label>
                <input v-model="teamForm.work_title" type="text" class="form-input" required>
              </div>
              <div>
                <label class="block text-sm font-medium mb-2">成员信息</label>
                <div class="flex gap-2 mb-2">
                  <button type="button" class="btn-outline text-xs" @click="openSelectTeamModal">
                    <i class="fas fa-users mr-1"></i>从团队选择
                  </button>
                </div>
                <div v-for="(member, index) in teamForm.members" :key="index" class="flex gap-2 mb-2">
                  <input v-model="member.name" type="text" class="form-input flex-1" placeholder="姓名">
                  <input v-model="member.student_id" type="text" class="form-input flex-1" placeholder="学号">
                  <button type="button" class="text-red-400" @click="removeMember(index)">
                    <i class="fas fa-times"></i>
                  </button>
                </div>
                <button type="button" class="btn-outline text-xs" @click="addMember">
                  <i class="fas fa-plus mr-1"></i>添加成员
                </button>
              </div>
            </div>
            <div class="flex justify-end gap-3 mt-6">
              <button type="button" class="btn-outline" @click="showAddTeamModal = false">取消</button>
              <button type="submit" class="btn-primary">添加</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 弹窗：从团队选择 -->
      <div v-if="showSelectTeamModal" class="modal-overlay" @click.self="showSelectTeamModal = false">
        <div class="modal-content modal-lg">
          <h3 class="text-lg font-bold mb-4">选择教学团队</h3>
          <div v-if="loadingClassTeams" class="text-center py-8 text-gray-400">
            <i class="fas fa-spinner fa-spin text-xl"></i>
            <p class="mt-2">加载中...</p>
          </div>
          <div v-else-if="classTeams.length === 0" class="text-center py-8 text-gray-400 text-sm">
            <i class="fas fa-users text-2xl mb-2"></i>
            <p>该班级暂无教学团队</p>
          </div>
          <div v-else class="max-h-[400px] overflow-y-auto space-y-3">
            <div
              v-for="team in classTeams"
              :key="team.id"
              class="border rounded-lg p-4 hover:shadow-sm cursor-pointer transition-all"
              :class="selectedEduTeam?.id === team.id ? 'border-blue-500 bg-blue-50' : 'hover:border-gray-300'"
              @click="selectEduTeam(team)"
            >
              <div class="flex items-start justify-between">
                <div>
                  <div class="flex items-center space-x-2">
                    <h5 class="font-semibold text-gray-800">{{ team.name }}</h5>
                    <span v-if="selectedEduTeam?.id === team.id" class="bg-blue-500 text-white px-2 py-0.5 rounded text-xs">
                      已选择
                    </span>
                  </div>
                  <p class="text-sm text-gray-500 mt-1">
                    <i class="fas fa-user mr-1"></i>队长: {{ team.leader_name || '-' }}
                  </p>
                  <div class="flex flex-wrap gap-1 mt-2">
                    <span
                      v-for="member in team.members"
                      :key="member.student_id"
                      class="bg-gray-100 text-gray-600 px-2 py-0.5 rounded text-xs"
                    >
                      {{ member.student_name || member.student_username || '未知' }}
                      {{ member.role === 'LEADER' ? '(队长)' : '' }}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div class="flex justify-end gap-3 mt-6">
            <button type="button" class="btn-outline" @click="showSelectTeamModal = false">取消</button>
            <button
              type="button"
              class="btn-primary"
              :disabled="!selectedEduTeam"
              @click="confirmSelectTeam"
            >
              确认选择
            </button>
          </div>
        </div>
      </div>

      <!-- 弹窗：批量导入组别 -->
      <div v-if="showImportModal" class="modal-overlay" @click.self="showImportModal = false">
        <div class="modal-content">
          <h3 class="text-lg font-bold mb-4">批量导入组别</h3>
          <div class="space-y-4">
            <div class="p-4 bg-gray-50 rounded">
              <p class="text-sm text-gray-600 mb-2">Excel格式要求：</p>
              <ul class="text-xs text-gray-500 list-disc list-inside">
                <li>第一行为表头</li>
                <li>必须包含"组号"和"作品名称"列</li>
                <li>成员信息列：成员1姓名、成员1学号、成员2姓名、成员2学号...</li>
              </ul>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">选择Excel文件</label>
              <input type="file" accept=".xlsx,.xls" class="form-input" @change="handleImportFile">
            </div>
            <div class="mt-3">
              <button type="button" class="text-sm text-blue-600 hover:underline" @click="downloadTemplate">
                <i class="fas fa-download mr-1"></i>下载模板
              </button>
            </div>
          </div>
          <div class="flex justify-end gap-3 mt-6">
            <button type="button" class="btn-outline" @click="showImportModal = false">取消</button>
            <button class="btn-primary" :disabled="!importFile" @click="importTeams">
              <i class="fas fa-upload mr-1"></i>导入
            </button>
          </div>
        </div>
      </div>

      <!-- 弹窗：添加评委 -->
      <div v-if="showAddJuryModal" class="modal-overlay" @click.self="showAddJuryModal = false">
        <div class="modal-content">
          <h3 class="text-lg font-bold mb-4">添加评委</h3>
          <form @submit.prevent="addJury">
            <div class="space-y-4">
              <div>
                <label class="block text-sm font-medium mb-2">选择评委用户 <span class="text-red-500">*</span></label>
                <select v-model="juryForm.jury_user_id" class="form-input" required>
                  <option :value="null">请选择</option>
                  <option v-for="u in availableUsers" :key="u.id" :value="u.id">
                    {{ u.real_name }} ({{ u.username }})
                  </option>
                </select>
              </div>
            </div>
            <div class="flex justify-end gap-3 mt-6">
              <button type="button" class="btn-outline" @click="showAddJuryModal = false">取消</button>
              <button type="submit" class="btn-primary">添加</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 弹窗：学生申请管理 -->
      <div v-if="showApplicationsModal" class="modal-overlay" @click.self="showApplicationsModal = false">
        <div class="modal-content max-w-3xl">
          <div class="flex items-center justify-between mb-6">
            <div class="flex items-center gap-3">
              <h3 class="text-lg font-bold">学生答辩申请</h3>
              <button
                v-if="pendingApplicationsCount > 0"
                class="px-3 py-1.5 text-xs font-bold text-white bg-green-600 hover:bg-green-700 rounded-lg transition-colors"
                @click="approveAllApplications"
                :disabled="approvingAll"
              >
                <i class="fas fa-check-double mr-1"></i>
                {{ approvingAll ? '审批中...' : '一键审批通过 (' + pendingApplicationsCount + ')' }}
              </button>
            </div>
            <button class="w-8 h-8 flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg" @click="showApplicationsModal = false">
              <i class="fas fa-times"></i>
            </button>
          </div>

          <div v-if="loadingApplications" class="text-center py-12">
            <i class="fas fa-spinner fa-spin text-2xl text-slate-400"></i>
            <p class="mt-2 text-slate-500">加载中...</p>
          </div>

          <div v-else-if="applications.length === 0" class="text-center py-12">
            <div class="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <i class="fas fa-inbox text-2xl text-slate-400"></i>
            </div>
            <p class="text-slate-500">暂无学生申请</p>
          </div>

          <div v-else class="space-y-4 max-h-[60vh] overflow-y-auto">
            <div
              v-for="app in applications"
              :key="app.id"
              :data-application-id="app.id"
              class="p-4 border border-slate-200 rounded-xl hover:border-slate-300 transition-colors"
              :class="{
                'bg-yellow-50 border-yellow-200': app.status === 'PENDING',
                'bg-green-50 border-green-200': app.status === 'APPROVED',
                'bg-red-50 border-red-200': app.status === 'REJECTED'
              }"
            >
              <div class="flex items-start justify-between mb-3">
                <div>
                  <h4 class="font-bold text-slate-900">{{ app.work_title }}</h4>
                  <p class="text-sm text-slate-500 mt-1">
                    申请人：{{ app.applicant_name }} | 提交时间：{{ formatDate(app.created_at) }}
                  </p>
                </div>
                <span
                  class="px-3 py-1 rounded-full text-xs font-bold"
                  :class="{
                    'bg-yellow-100 text-yellow-700': app.status === 'PENDING',
                    'bg-green-100 text-green-700': app.status === 'APPROVED',
                    'bg-red-100 text-red-700': app.status === 'REJECTED'
                  }"
                >
                  {{ getApplicationStatusText(app.status) }}
                </span>
              </div>

              <div class="mb-3">
                <p class="text-xs text-slate-400 font-bold uppercase mb-2">队伍成员</p>
                <div class="flex flex-wrap gap-2">
                  <span
                    v-for="(member, idx) in app.members"
                    :key="idx"
                    class="px-2 py-1 bg-white rounded text-sm text-slate-700 border border-slate-200"
                  >
                    {{ member.name }}
                    <span v-if="member.student_id" class="text-slate-400 text-xs ml-1">{{ member.student_id }}</span>
                  </span>
                </div>
              </div>

              <div v-if="app.status === 'REJECTED' && app.rejection_reason" class="mb-3 p-2 bg-red-50 rounded text-sm text-red-600">
                驳回原因：{{ app.rejection_reason }}
              </div>

              <div v-if="app.status === 'PENDING'" class="flex gap-2 pt-3 border-t border-slate-200">
                <button
                  class="px-4 py-2 text-sm font-bold text-white bg-green-600 hover:bg-green-700 rounded-lg transition-colors"
                  @click="approveApplication(app, 'APPROVED')"
                >
                  <i class="fas fa-check mr-1"></i>批准
                </button>
                <button
                  class="px-4 py-2 text-sm font-bold text-red-600 bg-red-50 hover:bg-red-100 rounded-lg transition-colors"
                  @click="openRejectDialog(app)"
                >
                  <i class="fas fa-times mr-1"></i>驳回
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 弹窗：学生申请答辩 -->
      <div v-if="showApplyModal" class="modal-overlay" @click.self="showApplyModal = false">
        <div class="modal-content max-w-2xl">
          <div class="flex items-center justify-between mb-6">
            <h3 class="text-lg font-bold">申请答辩 - {{ selectedSchedule?.title }}</h3>
            <button class="w-8 h-8 flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg" @click="showApplyModal = false">
              <i class="fas fa-times"></i>
            </button>
          </div>

          <div class="space-y-6">
            <!-- 作品名称 -->
            <div>
              <label class="block text-sm font-bold text-slate-700 mb-2">作品名称 *</label>
              <input
                v-model="applyForm.work_title"
                type="text"
                class="w-full px-4 py-2.5 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="请输入作品名称"
              >
            </div>

            <!-- 批量导入成员 -->
            <div>
              <div class="flex items-center justify-between mb-2">
                <label class="block text-sm font-bold text-slate-700">队伍成员</label>
                <div class="flex gap-2">
                  <button type="button" class="text-xs text-blue-600 hover:underline" @click="downloadApplyTemplate">
                    <i class="fas fa-download mr-1"></i>下载模板
                  </button>
                  <label class="text-xs text-blue-600 hover:underline cursor-pointer">
                    <i class="fas fa-upload mr-1"></i>导入Excel
                    <input type="file" accept=".xlsx,.xls,.csv" class="hidden" @change="handleImportMembers">
                  </label>
                </div>
              </div>
              <div class="border border-slate-200 rounded-xl overflow-hidden">
                <table class="w-full text-sm">
                  <thead class="bg-slate-50">
                    <tr>
                      <th class="px-3 py-2 text-left font-bold text-slate-600">姓名 *</th>
                      <th class="px-3 py-2 text-left font-bold text-slate-600">学号 *</th>
                      <th class="px-3 py-2 w-10"></th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(member, idx) in applyForm.members" :key="idx" class="border-t border-slate-100">
                      <td class="px-3 py-2">
                        <input v-model="member.name" type="text" class="w-full px-2 py-1 border border-slate-200 rounded focus:outline-none focus:ring-1 focus:ring-blue-500" placeholder="姓名">
                      </td>
                      <td class="px-3 py-2">
                        <input v-model="member.student_id" type="text" class="w-full px-2 py-1 border border-slate-200 rounded focus:outline-none focus:ring-1 focus:ring-blue-500" placeholder="学号">
                      </td>
                      <td class="px-3 py-2">
                        <button v-if="applyForm.members.length > 1" class="text-red-500 hover:text-red-700" @click="removeApplyMember(idx)">
                          <i class="fas fa-times"></i>
                        </button>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <button type="button" class="mt-2 px-3 py-1.5 text-xs font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors" @click="addApplyMember">
                <i class="fas fa-plus mr-1"></i>添加成员
              </button>
            </div>

            <!-- 上传PPT -->
            <div>
              <label class="block text-sm font-bold text-slate-700 mb-2">答辩PPT材料</label>
              <div
                class="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center hover:border-blue-400 transition-colors"
                :class="{ 'border-blue-500 bg-blue-50': applyPptFile }"
              >
                <input type="file" ref="applyPptInput" accept=".pdf" class="hidden" @change="handleApplyPptSelect">
                <div v-if="!applyPptFile">
                  <i class="fas fa-cloud-upload-alt text-3xl text-slate-400 mb-2"></i>
                  <p class="text-sm text-slate-600 mb-2">点击或拖拽文件到此处上传PDF</p>
                  <p class="text-xs text-slate-400">支持 .pdf 格式，大小不超过100MB</p>
                  <button type="button" class="mt-3 px-4 py-2 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors" @click="$refs.applyPptInput.click()">
                    选择文件
                  </button>
                </div>
                <div v-else class="flex items-center justify-between">
                  <div class="flex items-center gap-3">
                    <i class="fas fa-file-powerpoint text-2xl text-blue-600"></i>
                    <div class="text-left">
                      <p class="text-sm font-medium text-slate-700">{{ applyPptFile.name }}</p>
                      <p class="text-xs text-slate-400">{{ (applyPptFile.size / 1024 / 1024).toFixed(2) }} MB</p>
                    </div>
                  </div>
                  <button class="text-slate-400 hover:text-red-500" @click="applyPptFile = null">
                    <i class="fas fa-times"></i>
                  </button>
                </div>
              </div>
            </div>

            <!-- 提交按钮 -->
            <div class="flex justify-end gap-3 pt-4 border-t border-slate-200">
              <button type="button" class="px-6 py-2.5 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-xl transition-colors" @click="showApplyModal = false">
                取消
              </button>
              <button
                type="button"
                class="px-6 py-2.5 text-sm font-bold text-white bg-green-600 hover:bg-green-700 rounded-xl transition-colors disabled:opacity-50"
                @click="submitApplication"
                :disabled="submittingApplication || !canSubmitApply"
              >
                {{ submittingApplication ? '提交中...' : '提交申请' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- 弹窗：查看我的申请详情 -->
      <div v-if="showApplicationDetailModal" class="modal-overlay" @click.self="showApplicationDetailModal = false">
        <div class="modal-content max-w-lg">
          <div class="flex items-center justify-between mb-6">
            <h3 class="text-lg font-bold">我的申请详情</h3>
            <button class="w-8 h-8 flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg" @click="showApplicationDetailModal = false">
              <i class="fas fa-times"></i>
            </button>
          </div>

          <div v-if="myApplication" class="space-y-4">
            <div class="p-4 bg-slate-50 rounded-xl">
              <div class="flex items-center justify-between mb-3">
                <h4 class="font-bold text-lg text-slate-900">{{ myApplication.work_title }}</h4>
                <span
                  class="px-3 py-1 rounded-full text-xs font-bold"
                  :class="{
                    'bg-yellow-100 text-yellow-700': myApplication.status === 'PENDING',
                    'bg-green-100 text-green-700': myApplication.status === 'APPROVED',
                    'bg-red-100 text-red-700': myApplication.status === 'REJECTED'
                  }"
                >
                  {{ getApplicationStatusText(myApplication.status) }}
                </span>
              </div>
              <p class="text-sm text-slate-500">
                申请时间：{{ formatDate(myApplication.created_at) }}
              </p>
            </div>

            <!-- 成员信息 -->
            <div>
              <p class="text-xs text-slate-400 font-bold uppercase mb-2">队伍成员</p>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="(member, idx) in uniqueMyApplicationMembers"
                  :key="idx"
                  class="px-3 py-1.5 bg-slate-100 rounded-lg text-sm text-slate-700"
                >
                  {{ member.name }}
                  <span class="text-slate-400 text-xs ml-1">{{ member.student_id }}</span>
                </span>
              </div>
            </div>

            <!-- PPT信息 -->
            <div>
              <p class="text-xs text-slate-400 font-bold uppercase mb-2">答辩PPT</p>
              <div v-if="myApplication.ppt_url || myApplication.ppt_submitted" class="flex items-center justify-between p-3 bg-green-50 border border-green-200 rounded-xl">
                <div class="flex items-center gap-3">
                  <i class="fas fa-file-powerpoint text-xl text-green-600"></i>
                  <span class="text-sm text-green-700">已提交答辩材料</span>
                </div>
                <a :href="myApplication.ppt_url" target="_blank" class="text-sm text-blue-600 hover:underline">
                  查看
                </a>
              </div>
              <div v-else class="p-3 bg-slate-50 border border-slate-200 rounded-xl">
                <input type="file" ref="detailPptInput" accept=".pdf" class="hidden" @change="handleDetailPptSelect">
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-3">
                    <i class="fas fa-cloud-upload-alt text-xl text-slate-400"></i>
                    <span class="text-sm text-slate-500">待提交答辩材料</span>
                  </div>
                  <button
                    v-if="detailPptFile"
                    class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                    :disabled="uploadingPpt"
                    @click="uploadDetailPpt"
                  >
                    <i v-if="uploadingPpt" class="fas fa-spinner fa-spin mr-1"></i>
                    {{ uploadingPpt ? '上传中...' : '上传' }}
                  </button>
                  <button
                    v-else
                    class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                    @click="$refs.detailPptInput.click()"
                  >
                    选择文件
                  </button>
                </div>
                <div v-if="detailPptFile" class="mt-2 text-xs text-slate-500">
                  已选择: {{ detailPptFile.name }}
                </div>
              </div>
            </div>

            <!-- 驳回原因 -->
            <div v-if="myApplication.status === 'REJECTED' && myApplication.rejection_reason" class="p-3 bg-red-50 border border-red-200 rounded-xl">
              <p class="text-xs text-red-600 font-bold mb-1">驳回原因</p>
              <p class="text-sm text-red-700">{{ myApplication.rejection_reason }}</p>
            </div>
          </div>

          <div class="mt-6 flex justify-end">
            <button class="px-4 py-2 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors" @click="showApplicationDetailModal = false">
              关闭
            </button>
          </div>
        </div>
      </div>

      <!-- 弹窗：驳回原因 -->
      <div v-if="showRejectDialog" class="modal-overlay" @click.self="showRejectDialog = false">
        <div class="modal-content max-w-md">
          <h3 class="text-lg font-bold mb-4">驳回申请</h3>
          <div class="space-y-4">
            <div>
              <label class="block text-sm font-medium mb-2">驳回原因</label>
              <textarea
                v-model="rejectReason"
                class="form-input w-full h-24 resize-none"
                placeholder="请输入驳回原因（选填）"
              ></textarea>
            </div>
          </div>
          <div class="flex justify-end gap-3 mt-6">
            <button type="button" class="btn-outline" @click="showRejectDialog = false">取消</button>
            <button
              class="px-4 py-2 text-sm font-bold text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors"
              @click="confirmReject"
            >
              确认驳回
            </button>
          </div>
        </div>
      </div>

      <div v-if="showTeamDetailModal" class="modal-overlay" @click.self="showTeamDetailModal = false">
        <div class="modal-content" :class="showPptPreview ? 'max-w-4xl' : 'max-w-lg'">
          <div class="flex items-center justify-between mb-6">
            <h3 class="text-lg font-bold">队伍详情</h3>
            <div class="flex items-center gap-2">
              <button v-if="isStaff && !isEditingTeam" @click="startEditTeam" class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors">
                <i class="fas fa-edit mr-1"></i>修改
              </button>
              <template v-else-if="isStaff && isEditingTeam">
                <button @click="cancelEditTeam" class="px-3 py-1.5 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors">
                  取消
                </button>
                <button @click="saveEditTeam" class="px-3 py-1.5 text-sm font-medium text-white bg-blue-600 hover:bg-blue-100 rounded-lg transition-colors">
                  保存
                </button>
              </template>
              <button class="w-8 h-8 flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg" @click="closeTeamDetailModal">
                <i class="fas fa-times"></i>
              </button>
            </div>
          </div>

          <div v-if="selectedTeamDetail" class="space-y-6">
            <!-- 基本信息 -->
            <div class="bg-slate-50 rounded-xl p-4">
              <div class="flex items-center gap-4 mb-4">
                <template v-if="isEditingTeam">
                  <div class="w-16 h-16 bg-blue-600 rounded-xl flex flex-col items-center justify-center text-white">
                    <span class="text-[10px] font-bold opacity-80">组号</span>
                    <input v-model.number="editingTeam.team_number" type="number" class="w-12 bg-transparent text-2xl font-black text-center" min="1">
                  </div>
                  <div class="flex-1">
                    <input v-model="editingTeam.work_title" type="text" class="w-full text-xl font-bold text-slate-900 bg-white border border-blue-300 rounded-lg px-3 py-1">
                  </div>
                </template>
                <template v-else>
                  <div class="w-16 h-16 bg-blue-600 rounded-xl flex flex-col items-center justify-center text-white">
                    <span class="text-[10px] font-bold opacity-80">组号</span>
                    <span class="text-2xl font-black">{{ selectedTeamDetail.team_number }}</span>
                  </div>
                  <div>
                    <h4 class="text-xl font-bold text-slate-900">{{ selectedTeamDetail.work_title }}</h4>
                    <p class="text-sm text-slate-500 mt-1">
                      答辩顺序: 第 {{ selectedTeamDetail.display_order }} 位
                    </p>
                  </div>
                  <span
                    class="ml-auto px-3 py-1 rounded-full text-xs font-bold"
                    :class="{
                      'bg-slate-100 text-slate-600': selectedTeamDetail.status === 'PENDING',
                      'bg-blue-100 text-blue-600': selectedTeamDetail.status === 'PRESENTING',
                      'bg-yellow-100 text-yellow-600': selectedTeamDetail.status === 'SCORED',
                      'bg-green-100 text-green-600': selectedTeamDetail.status === 'FINISHED'
                    }"
                  >
                    {{ getTeamStatusText(selectedTeamDetail.status) }}
                  </span>
                </template>
              </div>

              <!-- 申请状态标签 -->
              <div v-if="selectedTeamDetail.apply_status" class="flex items-center gap-2">
                <span class="text-xs text-slate-500">申请方式:</span>
                <span
                  class="px-2 py-0.5 rounded text-xs font-bold"
                  :class="selectedTeamDetail.apply_status === 'APPROVED' ? 'bg-green-100 text-green-700' : 'bg-purple-100 text-purple-700'"
                >
                  {{ selectedTeamDetail.apply_status === 'APPROVED' ? '教师创建/已审批' : '学生申请中' }}
                </span>
              </div>
            </div>

            <!-- 成员信息 -->
            <div>
              <p class="text-xs text-slate-400 font-bold uppercase mb-3">队伍成员</p>
              <div class="space-y-2">
                <template v-if="isEditingTeam">
                  <div v-for="(member, idx) in editingTeam.members" :key="idx" class="flex items-center gap-2 p-3 bg-slate-50 rounded-xl">
                    <input v-model="member.name" type="text" class="form-input flex-1" placeholder="姓名">
                    <input v-model="member.student_id" type="text" class="form-input flex-1" placeholder="学号">
                    <button type="button" class="w-8 h-8 flex items-center justify-center text-red-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors" @click="editingTeam.members.splice(idx, 1)">
                      <i class="fas fa-times"></i>
                    </button>
                  </div>
                  <button type="button" class="btn-outline text-xs mt-2" @click="editingTeam.members.push({ name: '', student_id: '' })">
                    <i class="fas fa-plus mr-1"></i>添加成员
                  </button>
                </template>
                <template v-else>
                  <div
                    v-for="(member, idx) in uniqueTeamMembers"
                    :key="idx"
                    class="flex items-center justify-between p-3 bg-slate-50 rounded-xl"
                  >
                    <div class="flex items-center gap-3">
                      <div class="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                        <i class="fas fa-user text-blue-600 text-sm"></i>
                      </div>
                      <div>
                        <p class="font-medium text-slate-900">{{ member.name }}</p>
                        <p v-if="member.student_id" class="text-xs text-slate-500">{{ member.student_id }}</p>
                      </div>
                    </div>
                    <span
                      v-if="isLeader(member)"
                      class="px-2 py-0.5 bg-yellow-100 text-yellow-700 rounded text-xs font-bold"
                    >
                      组长
                    </span>
                  </div>
                  <div v-if="!selectedTeamDetail.members || selectedTeamDetail.members.length === 0" class="text-center py-4 text-slate-400 text-sm">
                    暂无成员信息
                  </div>
                </template>
              </div>
            </div>

            <!-- PPT信息 -->
            <div v-if="!isEditingTeam">
              <p class="text-xs text-slate-400 font-bold uppercase mb-3">答辩PPT</p>
              <div v-if="selectedTeamDetail.ppt_url" class="flex items-center justify-between p-4 bg-green-50 border border-green-200 rounded-xl">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                    <i class="fas fa-file-powerpoint text-green-600"></i>
                  </div>
                  <div>
                    <p class="text-sm font-medium text-green-800">已提交答辩材料</p>
                    <p class="text-xs text-green-600 truncate max-w-[200px]">{{ selectedTeamDetail.ppt_url.split('/').pop() }}</p>
                  </div>
                </div>
                <div class="flex items-center gap-2">
                  <button
                    v-if="selectedTeamDetail.pdf_url"
                    @click="togglePptPreview"
                    class="px-3 py-1.5 text-sm font-medium text-indigo-600 bg-indigo-50 hover:bg-indigo-100 rounded-lg transition-colors"
                  >
                    <i class="fas" :class="showPptPreview ? 'fa-eye-slash' : 'fa-eye'"></i>
                    {{ showPptPreview ? '关闭预览' : '预览' }}
                  </button>
                  <a
                    :href="selectedTeamDetail.ppt_url"
                    target="_blank"
                    class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                  >
                    <i class="fas fa-external-link-alt mr-1"></i>下载
                  </a>
                  <button
                    v-if="isCurrentUserLeaderOfSelectedTeam"
                    @click="deleteTeamPpt"
                    class="px-3 py-1.5 text-sm font-medium text-red-600 bg-red-50 hover:bg-red-100 rounded-lg transition-colors"
                  >
                    <i class="fas fa-trash-alt mr-1"></i>删除
                  </button>
                </div>
              </div>
              <div v-else class="flex items-center justify-between p-4 bg-slate-50 border border-slate-200 rounded-xl">
                <div class="flex items-center gap-3">
                  <div class="w-10 h-10 bg-slate-200 rounded-lg flex items-center justify-center">
                    <i class="fas fa-file-powerpoint text-slate-400"></i>
                  </div>
                  <div>
                    <p class="text-sm font-medium text-slate-700">待提交答辩材料</p>
                    <p class="text-xs text-slate-500">请队长上传答辩PDF</p>
                  </div>
                </div>
                <template v-if="isCurrentUserLeaderOfSelectedTeam">
                  <input type="file" ref="teamDetailPptInput" accept=".pdf" class="hidden" @change="handleTeamDetailPptSelect">
                  <button
                    v-if="teamDetailPptFile"
                    class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                    :disabled="uploadingPpt"
                    @click="uploadTeamDetailPpt"
                  >
                    <i v-if="uploadingPpt" class="fas fa-spinner fa-spin mr-1"></i>
                    {{ uploadingPpt ? '上传中...' : '上传' }}
                  </button>
                  <button
                    v-else
                    class="px-3 py-1.5 text-sm font-medium text-blue-600 bg-blue-50 hover:bg-blue-100 rounded-lg transition-colors"
                    @click="$refs.teamDetailPptInput.click()"
                  >
                    选择文件
                  </button>
                </template>
              </div>
              <div v-if="teamDetailPptFile" class="mt-2 text-xs text-slate-500">
                已选择: {{ teamDetailPptFile.name }}
              </div>
            </div>

            <!-- PDF 预览区域 -->
            <div v-if="showPptPreview && selectedTeamDetail.pdf_url" class="mt-4 border-2 border-indigo-100 rounded-2xl overflow-hidden bg-white shadow-inner">
              <div class="bg-slate-50 border-b border-slate-100 px-4 py-2 flex items-center justify-between">
                <span class="text-xs font-bold text-slate-500 uppercase">PDF 预览</span>
                <button @click="togglePptPreview" class="text-slate-400 hover:text-red-500 transition-colors">
                  <i class="fas fa-times"></i>
                </button>
              </div>
              <iframe
                :src="getPdfUrl(selectedTeamDetail.pdf_url)"
                class="w-full min-h-[500px]"
                frameborder="0"
              ></iframe>
            </div>

            <!-- 分数信息 -->
            <div v-if="!isEditingTeam && selectedTeamDetail.final_score !== null && selectedTeamDetail.final_score !== undefined">
              <p class="text-xs text-slate-400 font-bold uppercase mb-3">最终得分</p>
              <div class="text-4xl font-black text-blue-600 text-center py-4 bg-blue-50 rounded-xl">
                {{ selectedTeamDetail.final_score.toFixed(1) }} 分
              </div>
            </div>
          </div>
        </div>
      </div>

    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, inject, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { defenseAPI, eduAPI, dashboardAPI } from '@/api'
import { useSocket } from '@/utils/socket'
import * as XLSX from 'xlsx'

const currentRole = inject('currentRole', ref('student'))
const showToast = inject('showToast', () => {})
const currentClassId = inject('currentClassId', ref(1))

const { connect, on, off } = useSocket()

const isStaff = computed(() => ['teacher', 'admin'].includes(currentRole.value))
const isHost = computed(() => {
  if (!selectedSchedule.value?.host_user_id) return false
  const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
  const currentUserId = userInfo?.id || 0
  const hostUserId = parseInt(selectedSchedule.value.host_user_id) || 0
  return currentUserId === hostUserId
})

// 数据
const schedules = ref([])
const selectedSchedule = ref(null)
const teams = ref([])
const juries = ref([])
// removed invitedTeachers
const session = ref(null)
const availableUsers = ref([])
const teacherClasses = ref([])  // 教师班级列表

// 弹窗状态
const showCreateScheduleModal = ref(false)
const showEditScheduleModal = ref(false)
const editingSchedule = ref(null)
const showAddTeamModal = ref(false)
const isEditingTeam = ref(false)
const editingTeam = ref(null)
const showImportModal = ref(false)
const showAddJuryModal = ref(false)
const showSelectTeamModal = ref(false)  // 从团队选择弹窗
const showApplicationsModal = ref(false)  // 学生申请弹窗
const classTeams = ref([])  // 班级团队列表
const selectedEduTeam = ref(null)  // 选中的教学团队
const loadingClassTeams = ref(false)
const applications = ref([])  // 申请列表
const loadingApplications = ref(false)
const myApplication = ref(null)  // 学生自己的申请
const myTeam = ref(null)  // 学生被分配的队伍（老师分配的）
const cancelingApplication = ref(false)  // 撤回申请中
const showApplicationDetailModal = ref(false)  // 查看申请详情弹窗
const editingApplicationId = ref(null)  // 编辑中的申请ID
const approvingAll = ref(false)  // 一键审批中
const showRejectDialog = ref(false)
const rejectReason = ref('')
const currentRejectApp = ref(null)
const showTeamDetailModal = ref(false)  // 队伍详情弹窗
const selectedTeamDetail = ref(null)
const showApplyModal = ref(false)  // 学生申请弹窗
const applyForm = ref({
  work_title: '',
  members: [{ name: '', student_id: '' }],
  leader_id: null
})
const applyPptFile = ref(null)
const uploadingPpt = ref(false)
const detailPptFile = ref(null)
const teamDetailPptFile = ref(null)
const submittingApplication = ref(false)
// 邀请老师功能已简化

// 表单
const scheduleForm = ref({
  class_id: null,
  title: '',
  defense_date: '',
  start_time: '09:00',
  end_time: '17:00',
  location: '',
  presenting_time: 10,
  scoring_time: 1,
  defense_time: 5,
  needs_defense: false,
  needs_roadshow: true,
  score_dimensions: [{ name: '总分', weight: 100 }]
})

const scoreDimensionsTotal = computed(() => {
  return scheduleForm.value.score_dimensions.reduce((sum, dim) => sum + (dim.weight || 0), 0)
})

function addScoreDimension() {
  scheduleForm.value.score_dimensions.push({ name: '', weight: 0 })
}

function removeScoreDimension(index) {
  if (scheduleForm.value.score_dimensions.length > 1) {
    scheduleForm.value.score_dimensions.splice(index, 1)
    updateTotalWeight()
  }
}

function updateTotalWeight() {
  const dims = scheduleForm.value.score_dimensions
  if (dims.length > 0) {
    const otherTotal = dims.slice(1).reduce((sum, dim) => sum + (dim.weight || 0), 0)
    dims[0].weight = Math.max(0, 100 - otherTotal)
  }
}

const editScoreDimensionsTotal = computed(() => {
  if (!editingSchedule.value || !editingSchedule.value.score_dimensions) return 0
  return editingSchedule.value.score_dimensions.reduce((sum, dim) => sum + (dim.weight || 0), 0)
})

function addEditScoreDimension() {
  if (editingSchedule.value) {
    editingSchedule.value.score_dimensions.push({ name: '', weight: 0 })
  }
}

function removeEditScoreDimension(index) {
  if (editingSchedule.value && editingSchedule.value.score_dimensions.length > 1) {
    editingSchedule.value.score_dimensions.splice(index, 1)
    updateEditTotalWeight()
  }
}

function updateEditTotalWeight() {
  if (!editingSchedule.value) return
  const dims = editingSchedule.value.score_dimensions
  if (dims.length > 0) {
    const otherTotal = dims.slice(1).reduce((sum, dim) => sum + (dim.weight || 0), 0)
    dims[0].weight = Math.max(0, 100 - otherTotal)
  }
}

const teamForm = ref({
  team_number: 1,
  work_title: '',
  members: [{ name: '', student_id: '' }]
})



const juryForm = ref({
  jury_user_id: null
})

const importFile = ref(null)

// 计算属性
// PDF 预览相关
const showPptPreview = ref(false)

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function togglePptPreview() {
  showPptPreview.value = !showPptPreview.value
}

function getPdfUrl(url) {
  if (!url) return ''
  if (url.startsWith('/')) {
    return API_BASE_URL + url
  }
  return url
}

// 监听队伍详情变化，重置预览状态
watch(() => selectedTeamDetail.value, () => {
  showPptPreview.value = false
})

const canPublish = computed(() => {
  return teams.value.length >= 1
})

const canDelete = computed(() => {
  if (!selectedSchedule.value) return false
  const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
  return userInfo?.role === 'ADMIN' || selectedSchedule.value.host_user_id === userInfo?.id
})

const completedProgress = computed(() => {
  if (teams.value.length === 0) return 0
  const finished = teams.value.filter(t => t.status === 'FINISHED').length
  return Math.round((finished / teams.value.length) * 100)
})

const statusText = computed(() => {
  const map = {
    'DRAFT': '草稿',
    'PUBLISHED': '已发布',
    'IN_PROGRESS': '进行中',
    'FINISHED': '已完成'
  }
  return map[selectedSchedule.value?.status] || ''
})

const statusClass = computed(() => {
  const map = {
    'DRAFT': 'bg-gray-100 text-gray-600',
    'PUBLISHED': 'bg-blue-100 text-blue-600',
    'IN_PROGRESS': 'bg-green-100 text-green-600',
    'FINISHED': 'bg-gray-100 text-gray-500'
  }
  return map[selectedSchedule.value?.status] || ''
})

const pendingApplicationsCount = computed(() => {
  return applications.value.filter(a => a.status === 'PENDING').length
})

const pendingApplicationsList = computed(() => {
  return applications.value.filter(a => a.status === 'PENDING')
})

const canSubmitApply = computed(() => {
  return applyForm.value.work_title.trim() &&
    applyForm.value.members.some(m => m.name.trim() && m.student_id.trim())
})

const uniqueTeamMembers = computed(() => {
  if (!selectedTeamDetail.value?.members || !Array.isArray(selectedTeamDetail.value.members)) return []
  const seen = new Set()
  return selectedTeamDetail.value.members.filter(m => {
    const key = m.user_id || m.student_id || m.name
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
})

// 当前用户是否为选中队伍的队长或教师/管理员
const isCurrentUserLeaderOfSelectedTeam = computed(() => {
  // 教师或管理员可以直接上传PPT
  if (isStaff.value) return true

  if (!selectedTeamDetail.value) return false
  const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')

  // 1. 如果有明确的 leader_id 字段
  if (selectedTeamDetail.value.leader_id && userInfo.id) {
    return String(selectedTeamDetail.value.leader_id) === String(userInfo.id)
  }

  // 2. 检查成员列表中的 leader 标记
  if (selectedTeamDetail.value.members && Array.isArray(selectedTeamDetail.value.members)) {
    // 优先匹配当前用户在成员列表中的角色
    const currentUserInMembers = selectedTeamDetail.value.members.find(m => {
      if (m.user_id && userInfo.id) return String(m.user_id) === String(userInfo.id)
      return m.student_id === userInfo.student_id || m.name === userInfo.real_name
    })

    if (currentUserInMembers && currentUserInMembers.role === 'LEADER') {
      return true
    }
  }

  // 3. 回退方案：默认第一个成员是队长（针对旧数据或未标记角色的数据）
  if (uniqueTeamMembers.value.length > 0) {
    const leader = uniqueTeamMembers.value[0]
    if (leader.user_id && userInfo.id) {
      return String(leader.user_id) === String(userInfo.id)
    }
    return (leader.student_id && leader.student_id === userInfo.student_id) ||
           (leader.name && leader.name === userInfo.real_name)
  }

  return false
})

const uniqueMyApplicationMembers = computed(() => {
  if (!myApplication.value?.members) return []
  const seen = new Set()
  return myApplication.value.members.filter(m => {
    const key = m.user_id || m.student_id || m.name
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
})

// 方法
function isLeader(member) {
  // 假设第一个成员是组长（因为申请时第一个成员通常是组长）
  const members = uniqueTeamMembers.value
  return members.length > 0 && members[0].name === member.name && members[0].student_id === member.student_id
}

function stringToColor(str) {
  if (!str) return '#6366f1'
  const colors = ['#6366f1', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#3b82f6', '#ef4444']
  let hash = 0
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash)
  }
  return colors[Math.abs(hash) % colors.length]
}

function formatMembers(members) {
  if (!members || !Array.isArray(members)) return ''
  return members.map(m => m.name || m.student_id).join('、')
}

function getScheduleStatusText(status) {
  const map = {
    'DRAFT': '草稿',
    'PUBLISHED': '已发布',
    'IN_PROGRESS': '进行中',
    'FINISHED': '已完成'
  }
  return map[status] || status
}

function getTeamStatusText(status) {
  const map = {
    'PENDING': '待答辩',
    'PRESENTING': '答辩中',
    'SCORED': '已评分',
    'FINISHED': '已完成'
  }
  return map[status] || status
}

async function loadSchedules() {
  try {
    // 教师可以看所有有权访问的答辩（不限制班级）
    // 学生只看当前班级的答辩
    const params = isStaff.value ? {} : { class_id: currentClassId.value }
    const data = await defenseAPI.getSchedules(params)
    schedules.value = data || []
    if (schedules.value.length > 0 && !selectedSchedule.value) {
      selectSchedule(schedules.value[0])
    }
  } catch (error) {
    // 静默失败
  }
}

async function selectSchedule(schedule) {
  selectedSchedule.value = schedule
  selectedTeamDetail.value = null
  isEditingTeam.value = false
  teams.value = []
  juries.value = []
  session.value = null
  const promises = [loadTeams(), loadJuries()]
  if (isStaff.value) {
    promises.push(loadSession())
    promises.push(loadApplications())
  } else {
    promises.push(loadMyApplication())
    promises.push(loadMyTeam())
  }
  await Promise.all(promises)
}

async function loadTeams() {
  if (!selectedSchedule.value) return
  try {
    const data = await defenseAPI.getTeams(selectedSchedule.value.id)
    teams.value = (data || []).sort((a, b) => (a.display_order || 0) - (b.display_order || 0))
    // 同步更新 selectedTeamDetail
    if (selectedTeamDetail.value?.id) {
      const updated = teams.value.find(t => t.id === selectedTeamDetail.value.id)
      if (updated) {
        selectedTeamDetail.value = { ...updated }
      }
    }
  } catch (error) {
    // 静默失败
  }
}


async function loadJuries() {
  if (!selectedSchedule.value) return
  try {
    const data = await defenseAPI.getJuries(selectedSchedule.value.id)
    juries.value = data || []
  } catch (error) {
    // 静默失败
  }
}

async function loadSession() {
  if (!selectedSchedule.value) return
  try {
    if (selectedSchedule.value.status === 'IN_PROGRESS') {
      const data = await defenseAPI.createSession(selectedSchedule.value.id)
      session.value = data
    }
  } catch (error) {
    // 静默失败
  }
}

async function loadAvailableUsers() {
  try {
    const data = await eduAPI.getTeachers()
    // 后端返回 { items: [...] } 格式
    availableUsers.value = data?.items || data || []
  } catch (error) {
    // 静默失败
  }
}

async function createSchedule() {
  try {
    const result = await defenseAPI.createSchedule({
      class_id: scheduleForm.value.class_id,
      title: scheduleForm.value.title,
      defense_date: scheduleForm.value.defense_date,
      start_time: scheduleForm.value.start_time,
      end_time: scheduleForm.value.end_time,
      location: scheduleForm.value.location,
      requirements: scheduleForm.value.requirements,
      presenting_time: scheduleForm.value.presenting_time * 60,
      scoring_time: scheduleForm.value.scoring_time * 60,
      defense_time: (scheduleForm.value.defense_time || 0) * 60,
      needs_defense: scheduleForm.value.needs_defense,
      needs_roadshow: scheduleForm.value.needs_roadshow,
      score_dimensions: scheduleForm.value.score_dimensions.filter(d => d.name && d.weight > 0)
    })
    showToast('创建成功', 'success')
    showCreateScheduleModal.value = false
    scheduleForm.value = {
      class_id: scheduleForm.value.class_id || currentClassId.value || '',
      title: '',
      defense_date: '',
      start_time: '09:00',
      end_time: '17:00',
      location: '',
      presenting_time: 10,
      scoring_time: 1,
      defense_time: 5,
      needs_defense: false,
      needs_roadshow: true,
      score_dimensions: [{ name: '总分', weight: 100 }]
    }
    await loadSchedules()
    // 自动选中新建的安排并加载其数据
    if (result?.id) {
      selectedSchedule.value = schedules.value.find(s => s.id === result.id) || result
      // 加载新安排的组别和评委
      await Promise.all([
        loadTeams(),
        loadJuries()
      ])
    }
  } catch (error) {
    showToast(error?.response?.data?.detail || '创建失败', 'error')
  }
}

async function openEditScheduleModal(schedule) {
  editingSchedule.value = JSON.parse(JSON.stringify(schedule))
  editingSchedule.value.presenting_time = Math.round((schedule.presenting_time || 600) / 60)
  editingSchedule.value.scoring_time = Math.round((schedule.scoring_time || 60) / 60)
  editingSchedule.value.defense_time = Math.round((schedule.defense_time || 300) / 60)
  if (!editingSchedule.value.score_dimensions || editingSchedule.value.score_dimensions.length === 0) {
    editingSchedule.value.score_dimensions = [{ name: '总分', weight: 100 }]
  }
  showEditScheduleModal.value = true
}

function canEditSchedule(schedule) {
  return schedule?.status === 'DRAFT'
}

async function updateSchedule() {
  try {
    await defenseAPI.updateSchedule(editingSchedule.value.id, {
      class_id: editingSchedule.value.class_id,
      title: editingSchedule.value.title,
      defense_date: editingSchedule.value.defense_date,
      start_time: editingSchedule.value.start_time,
      end_time: editingSchedule.value.end_time,
      location: editingSchedule.value.location,
      requirements: editingSchedule.value.requirements,
      presenting_time: editingSchedule.value.presenting_time * 60,
      scoring_time: editingSchedule.value.scoring_time * 60,
      defense_time: (editingSchedule.value.defense_time || 0) * 60,
      needs_defense: editingSchedule.value.needs_defense,
      needs_roadshow: editingSchedule.value.needs_roadshow,
      score_dimensions: editingSchedule.value.score_dimensions.filter(d => d.name && d.weight > 0)
    })
    showToast('更新成功', 'success')
    showEditScheduleModal.value = false
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '更新失败', 'error')
  }
}

async function addTeam() {
  try {
    await defenseAPI.createTeam(selectedSchedule.value.id, {
      team_number: teamForm.value.team_number,
      work_title: teamForm.value.work_title,
      members: teamForm.value.members.filter(m => m.name)
    })
    showToast('添加成功', 'success')
    showAddTeamModal.value = false
    teamForm.value = { team_number: teams.value.length + 1, work_title: '', members: [{ name: '', student_id: '' }] }
    await loadTeams()
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '添加失败', 'error')
  }
}

function closeTeamDetailModal() {
  showTeamDetailModal.value = false
  isEditingTeam.value = false
}

function startEditTeam() {
  editingTeam.value = {
    id: selectedTeamDetail.value.id,
    team_number: selectedTeamDetail.value.team_number,
    work_title: selectedTeamDetail.value.work_title,
    members: selectedTeamDetail.value.members ? [...selectedTeamDetail.value.members] : []
  }
  isEditingTeam.value = true
}

function cancelEditTeam() {
  isEditingTeam.value = false
  editingTeam.value = null
}

async function saveEditTeam() {
  try {
    await defenseAPI.updateTeam(editingTeam.value.id, {
      team_number: editingTeam.value.team_number,
      work_title: editingTeam.value.work_title,
      members: editingTeam.value.members.filter(m => m.name)
    })
    showToast('更新成功', 'success')
    isEditingTeam.value = false
    await loadTeams()
    await loadScheduleDetail()
  } catch (error) {
    showToast(error?.response?.data?.detail || '更新失败', 'error')
  }
}

function addMember() {
  teamForm.value.members.push({ name: '', student_id: '' })
}

function removeMember(index) {
  teamForm.value.members.splice(index, 1)
}

// 从团队选择功能
async function openSelectTeamModal() {
  if (!selectedSchedule.value?.class_id) {
    showToast('请先选择答辩场次', 'warning')
    return
  }
  showSelectTeamModal.value = true
  selectedEduTeam.value = null
  await loadClassTeams()
}

async function loadClassTeams() {
  loadingClassTeams.value = true
  try {
    const res = await defenseAPI.getClassTeams(selectedSchedule.value.class_id)
    classTeams.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    // 静默失败
  } finally {
    loadingClassTeams.value = false
  }
}

function selectEduTeam(team) {
  if (selectedEduTeam.value?.id === team.id) {
    selectedEduTeam.value = null
  } else {
    selectedEduTeam.value = team
  }
}

function confirmSelectTeam() {
  if (!selectedEduTeam.value) return
  // 将选中团队的成员填入 teamForm
  teamForm.value.members = selectedEduTeam.value.members.map(m => ({
    name: m.student_name || m.student_username || '',
    student_id: m.student_username || ''
  }))
  showSelectTeamModal.value = false
}

async function moveTeam(teamId, direction) {
  if (!selectedSchedule.value || selectedSchedule.value.status !== 'DRAFT') return
  const currentIndex = teams.value.findIndex(t => t.id === teamId)
  if (currentIndex === -1) return
  const targetIndex = currentIndex + direction
  if (targetIndex < 0 || targetIndex >= teams.value.length) return

  // 复制数组并移动位置
  const newTeams = [...teams.value]
  const [movedTeam] = newTeams.splice(currentIndex, 1)
  newTeams.splice(targetIndex, 0, movedTeam)

  // 分配新的顺序值，逐个更新
  try {
    for (let i = 0; i < newTeams.length; i++) {
      await defenseAPI.updateTeamOrder(newTeams[i].id, i + 1)
    }
    await loadTeams()
    showToast('排序成功', 'success')
  } catch (error) {
    console.error('排序失败:', error)
    showToast('排序失败: ' + (error.response?.data?.detail || error.message), 'error')
    await loadTeams()
  }
}

async function deleteTeam(teamId) {
  if (!confirm('确定删除该组别？')) return
  try {
    await defenseAPI.deleteTeam(teamId)
    showToast('删除成功', 'success')
    await loadTeams()
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '删除失败', 'error')
  }
}

function handleImportFile(event) {
  importFile.value = event.target.files[0]
}

function downloadTemplate() {
  const headers = ["组号", "作品名称", "成员1姓名", "成员1学号", "成员2姓名", "成员2学号"]
  const sampleData = [
    ["1", "AI智能系统", "张三", "2021001", "李四", "2021002"],
    ["2", "智能分析平台", "王五", "2021003", "赵六", "2021004"]
  ]
  const wsData = [headers, ...sampleData]
  const ws = XLSX.utils.aoa_to_sheet(wsData)
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, '组别导入模板')
  XLSX.writeFile(wb, '答辩组别导入模板.xlsx')
}

async function importTeams() {
  if (!importFile.value) return
  try {
    const result = await defenseAPI.importTeams(selectedSchedule.value.id, importFile.value)
    if (result.success) {
      showToast(`成功导入 ${result.imported_count} 组`, 'success')
      showImportModal.value = false
      importFile.value = null
      await loadTeams()
      await loadSchedules()
    } else {
      showToast(result.message || '导入失败', 'error')
    }
  } catch (error) {
    showToast(error?.response?.data?.detail || '导入失败', 'error')
  }
}

async function addJury() {
  if (!juryForm.value.jury_user_id) {
    showToast('请选择评委', 'error')
    return
  }
  try {
    await defenseAPI.createJury(selectedSchedule.value.id, {
      jury_user_id: parseInt(juryForm.value.jury_user_id)
    })
    showToast('添加成功', 'success')
    showAddJuryModal.value = false
    juryForm.value = { jury_user_id: null }
    await loadJuries()
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '添加失败', 'error')
  }
}

async function deleteJury(juryId) {
  if (!confirm('确定删除该评委？')) return
  try {
    await defenseAPI.deleteJury(juryId)
    showToast('删除成功', 'success')
    await loadJuries()
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '删除失败', 'error')
  }
}

async function deleteSchedule() {
  if (!confirm('确定删除该答辩安排？删除后无法恢复！')) return
  try {
    await defenseAPI.deleteSchedule(selectedSchedule.value.id)
    showToast('删除成功', 'success')
    selectedSchedule.value = null
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '删除失败', 'error')
  }
}


async function publishSchedule() {
  if (!canPublish.value) return
  try {
    await defenseAPI.publishSchedule(selectedSchedule.value.id)
    selectedSchedule.value = { ...selectedSchedule.value, status: 'PUBLISHED' }
    showToast('发布成功', 'success')
    await loadSchedules()
  } catch (error) {
    showToast(error?.response?.data?.detail || '发布失败', 'error')
  }
}

function openLiveControl() {
  if (!selectedSchedule.value?.id) return
  const scheduleId = selectedSchedule.value.id
  const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')
  const currentUserId = userInfo?.id || 0
  const hostUserId = parseInt(selectedSchedule.value.host_user_id) || 0
  const userRole = (userInfo?.role || '').toLowerCase()
  const isHost = currentUserId === hostUserId

  if (isHost) {
    // 主持人进入控制端
    window.location.href = `/defense/live/${scheduleId}`
  } else {
    // 评委和学生都进入大屏端
    window.location.href = `/defense/screen?schedule=${scheduleId}`
  }
}

// 申请答辩弹窗相关
function openApplyModal() {
  if (!selectedSchedule.value) {
    showToast('请先选择一个答辩场次', 'warning')
    return
  }
  if (selectedSchedule.value.status !== 'DRAFT') {
    showToast('该场次已开始或已结束，无法申请答辩', 'warning')
    return
  }
  applyForm.value = {
    work_title: '',
    members: [{ name: '', student_id: '' }],
    leader_id: null
  }
  applyPptFile.value = null
  showApplyModal.value = true
}

function addApplyMember() {
  applyForm.value.members.push({ name: '', student_id: '' })
}

function removeApplyMember(idx) {
  applyForm.value.members.splice(idx, 1)
}

function downloadApplyTemplate() {
  var headers = ["姓名", "学号"]
  var sampleData = [["张三", "2021001"], ["李四", "2021002"], ["王五", "2021003"]]
  var csvContent = headers.join(",") + String.fromCharCode(10) + sampleData.map(function(row) { return row.join(",") }).join(String.fromCharCode(10))
  var blob = new Blob([String.fromCharCode(65279) + csvContent], { type: "text/csv;charset=utf-8;" })
  var link = document.createElement("a")
  link.href = URL.createObjectURL(blob)
  link.download = "答辩成员导入模板.csv"
  link.click()
}

function handleImportMembers(event) {
  const file = event.target.files[0]
  if (!file) return

  const reader = new FileReader()
  reader.onload = function(e) {
    try {
      const text = e.target.result
      const lines = text.split('\n').filter(line => line.trim())
      if (lines.length < 2) {
        showToast('文件格式错误或没有数据', 'error')
        return
      }

      // 跳过表头，解析数据
      const newMembers = []
      for (let i = 1; i < lines.length; i++) {
        const cols = lines[i].split(',').map(c => c.trim())
        if (cols[0]) {
          newMembers.push({
            name: cols[0] || '',
            student_id: cols[1] || ''
          })
        }
      }

      if (newMembers.length > 0) {
        applyForm.value.members = newMembers
        showToast(`成功导入 ${newMembers.length} 个成员`, 'success')
      }
    } catch (error) {
      console.error('解析文件失败:', error)
      showToast('解析文件失败', 'error')
    }
  }
  reader.readAsText(file)
  event.target.value = ''
}

function handleApplyPptSelect(event) {
  const file = event.target.files[0]
  if (file) {
    if (!file.name.endsWith('.pdf')) {
      showToast('只支持PDF文件(.pdf)', 'error')
      return
    }
    if (file.size > 100 * 1024 * 1024) {
      showToast('文件大小不能超过100MB', 'error')
      return
    }
    applyPptFile.value = file
  }
  event.target.value = ''
}

function handleDetailPptSelect(event) {
  const file = event.target.files[0]
  if (file) {
    if (!file.name.endsWith('.pdf')) {
      showToast('只支持PDF文件(.pdf)', 'error')
      return
    }
    if (file.size > 100 * 1024 * 1024) {
      showToast('文件大小不能超过100MB', 'error')
      return
    }
    detailPptFile.value = file
  }
  event.target.value = ''
}

async function uploadDetailPpt() {
  if (!detailPptFile.value || !myApplication.value?.team_id) {
    showToast('请先选择文件', 'error')
    return
  }

  uploadingPpt.value = true
  try {
    const res = await defenseAPI.uploadTeamPpt(myApplication.value.team_id, detailPptFile.value)
    showToast('上传成功', 'success')
    detailPptFile.value = null
    
    // 立即更新当前显示的 PPT 状态
    const pptUrl = res?.data?.ppt_url || res?.ppt_url
    if (pptUrl) {
      if (myApplication.value) {
        myApplication.value.ppt_url = pptUrl
        myApplication.value.ppt_submitted = true
      }
      if (selectedTeamDetail.value && selectedTeamDetail.value.id === myApplication.value.team_id) {
        selectedTeamDetail.value.ppt_url = pptUrl
        selectedTeamDetail.value.ppt_submitted = true
      }
    }
    
    // 刷新申请详情
    await loadMyApplication()
  } catch (e) {
    console.error('上传PPT失败', e)
    showToast('上传失败', 'error')
  } finally {
    uploadingPpt.value = false
  }
}

function handleTeamDetailPptSelect(event) {
  const file = event.target.files[0]
  if (file) {
    if (!file.name.endsWith('.pdf')) {
      showToast('只支持PDF文件(.pdf)', 'error')
      return
    }
    if (file.size > 100 * 1024 * 1024) {
      showToast('文件大小不能超过100MB', 'error')
      return
    }
    teamDetailPptFile.value = file
  }
  event.target.value = ''
}

async function uploadTeamDetailPpt() {
  if (!teamDetailPptFile.value || !selectedTeamDetail.value?.id) {
    showToast('请先选择文件', 'error')
    return
  }

  uploadingPpt.value = true
  try {
    const res = await defenseAPI.uploadTeamPpt(selectedTeamDetail.value.id, teamDetailPptFile.value)
    showToast('上传成功', 'success')
    teamDetailPptFile.value = null
    
    // 立即更新当前显示的 PPT 状态
    const pptUrl = res?.data?.ppt_url || res?.ppt_url
    if (pptUrl) {
      selectedTeamDetail.value.ppt_url = pptUrl
      selectedTeamDetail.value.ppt_submitted = true
      
      // 同步更新其他相关状态
      if (myTeam.value && myTeam.value.id === selectedTeamDetail.value.id) {
        myTeam.value.ppt_url = pptUrl
        myTeam.value.ppt_submitted = true
      }
      if (myApplication.value && myApplication.value.team_id === selectedTeamDetail.value.id) {
        myApplication.value.ppt_url = pptUrl
        myApplication.value.ppt_submitted = true
      }
    }
    
    // 刷新队伍列表和我的队伍
    await loadTeams()
    if (myTeam.value) {
      await loadMyTeam()
    }
  } catch (e) {
    console.error('上传PPT失败', e)
    showToast('上传失败', 'error')
  } finally {
    uploadingPpt.value = false
  }
}

async function deleteTeamPpt() {
  if (!selectedTeamDetail.value?.id) return
  if (!confirm('确定要删除已上传的答辩PPT吗？')) return

  try {
    await defenseAPI.deleteTeamPpt(selectedTeamDetail.value.id)
    showToast('PPT已删除', 'success')

    // 立即更新本地状态
    selectedTeamDetail.value.ppt_url = null
    selectedTeamDetail.value.ppt_submitted = false

    // 同步更新其他相关状态
    if (myTeam.value && myTeam.value.id === selectedTeamDetail.value.id) {
      myTeam.value.ppt_url = null
      myTeam.value.ppt_submitted = false
    }
    if (myApplication.value && myApplication.value.team_id === selectedTeamDetail.value.id) {
      myApplication.value.ppt_url = null
      myApplication.value.ppt_submitted = false
    }

    // 刷新队伍列表
    await loadTeams()
    if (myTeam.value) {
      await loadMyTeam()
    }
  } catch (e) {
    console.error('删除PPT失败', e)
    showToast('删除失败', 'error')
  }
}

async function submitApplication() {
  if (!selectedSchedule.value) {
    showToast('请先选择一个答辩场次', 'error')
    return
  }

  const validMembers = applyForm.value.members.filter(m => m.name.trim() && m.student_id.trim())
  if (!applyForm.value.work_title.trim() || validMembers.length === 0) {
    showToast('请填写作品名称和至少一个成员（姓名和学号必填）', 'error')
    return
  }

  submittingApplication.value = true
  try {
    const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}')

    await defenseAPI.submitApplication(selectedSchedule.value.id, {
      work_title: applyForm.value.work_title.trim(),
      members: validMembers.map(m => ({
        name: m.name.trim(),
        student_id: m.student_id.trim()
      })),
      leader_id: userInfo.id
    })

    showToast('申请提交成功！', 'success')
    showApplyModal.value = false
    // 刷新我的申请状态
    await loadMyApplication()
  } catch (error) {
    showToast(error?.response?.data?.detail || '提交申请失败', 'error')
  } finally {
    submittingApplication.value = false
  }
}

onMounted(async () => {
  // 加载教师班级列表
  if (isStaff.value) {
    try {
      const res = await dashboardAPI.getTeacherClasses()
      console.log('班级列表响应:', res)
      teacherClasses.value = res || []
      // 设置默认班级
      if (teacherClasses.value.length > 0 && !scheduleForm.value.class_id) {
        // 优先使用当前教学设置的班级，否则使用第一个班级
        const currentClass = teacherClasses.value.find(c => c.id === currentClassId.value)
        scheduleForm.value.class_id = currentClass ? currentClass.id : teacherClasses.value[0].id
      }
    } catch (error) {
      console.error('加载班级列表失败', error)
      showToast('加载班级列表失败', 'error')
    }
    await loadAvailableUsers()
  }
  
  await loadSchedules()
  
  // 连接 Socket
  connect({ classId: currentClassId.value })
  on('defense_update', handleSocketUpdate)
})

onUnmounted(() => {
  off('defense_update', handleSocketUpdate)
})

function handleSocketUpdate(data) {
  // 如果是当前选中的答辩安排更新，刷新数据
  if (selectedSchedule.value && (data.schedule_id === selectedSchedule.value.id || data.action === 'score_submitted')) {
    console.log('收到答辩更新通知:', data)
    // 刷新组别、评委和现场状态
    loadTeams()
    loadJuries()
    if (isStaff.value) {
      loadSession()
    }
    // 也要刷新安排列表，因为状态（如"进行中"）可能改变
    loadSchedules()
  }
}

function openApplicationDetail(app) {
  // 点击申请中的组别，直接打开审批弹窗并滚动到该申请
  openApplicationsModal()
  // 等待弹窗打开后滚动到对应申请
  setTimeout(() => {
    const element = document.querySelector(`[data-application-id="${app.id}"]`)
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, 100)
}

async function openApplicationsModal() {
  showApplicationsModal.value = true
  await loadApplications()
}

async function loadApplications() {
  if (!selectedSchedule.value) return
  // 只有教师/管理员才能查看所有申请列表
  if (!isStaff.value) return

  loadingApplications.value = true
  try {
    const scheduleId = selectedSchedule.value.id
    const data = await defenseAPI.getApplications(scheduleId)
    applications.value = Array.isArray(data) ? data : (data?.data || [])
  } catch (error) {
    // 后端接口可能未部署，静默失败
    applications.value = []
  } finally {
    loadingApplications.value = false
  }
}

async function loadMyApplication() {
  if (!selectedSchedule.value || isStaff.value) return
  try {
    const res = await defenseAPI.getMyApplication(selectedSchedule.value.id)
    myApplication.value = res?.data || res || null
  } catch (error) {
    // 静默失败
    myApplication.value = null
  }
}

async function loadMyTeam() {
  if (!selectedSchedule.value || isStaff.value) return
  try {
    const res = await defenseAPI.getMyTeam(selectedSchedule.value.id)
    const data = res?.data || res || null
    // 确保 members 是数组，如果不是则设为空数组
    if (data && !Array.isArray(data.members)) {
      data.members = []
    }
    myTeam.value = data
  } catch (error) {
    // 静默失败
    myTeam.value = null
  }
}

function openMyApplicationDetail() {
  if (!myApplication.value) return
  showApplicationDetailModal.value = true
}

function openTeamDetail(team) {
  // 兼容点击事件作为第一个参数的情况
  if (team && team instanceof Event) {
    team = null
  }
  
  if (team) {
    selectedTeamDetail.value = team
  } else if (myTeam.value) {
    selectedTeamDetail.value = { ...myTeam.value }
  } else {
    return
  }
  teamDetailPptFile.value = null  // 重置已选文件
  showTeamDetailModal.value = true
}

function openEditApplication() {
  if (!myApplication.value) return
  // 先撤回原申请，再打开表单重新填写
  if (confirm('编辑需要先撤回原申请，确定要继续吗？')) {
    cancelMyApplicationAndEdit()
  }
}

async function cancelMyApplicationAndEdit() {
  try {
    await defenseAPI.cancelApplication(myApplication.value.id)
    // 填充申请数据到表单
    applyForm.value.work_title = myApplication.value.work_title
    applyForm.value.members = myApplication.value.members.map(m => ({
      name: m.name || '',
      student_id: m.student_id || ''
    }))
    applyForm.value.leader_id = myApplication.value.leader_id
    myApplication.value = null
    showApplyModal.value = true
  } catch (error) {
    showToast('操作失败', 'error')
  }
}

async function cancelMyApplication() {
  if (!myApplication.value || cancelingApplication.value) return
  if (!confirm('确定要撤回申请吗？')) return

  cancelingApplication.value = true
  try {
    await defenseAPI.cancelApplication(myApplication.value.id)
    showToast('申请已撤回', 'success')
    myApplication.value = null
    // 刷新组别列表
    await loadTeams()
  } catch (error) {
    showToast(error?.response?.data?.detail || '撤回失败', 'error')
  } finally {
    cancelingApplication.value = false
  }
}

function getApplicationStatusText(status) {
  const map = {
    'PENDING': '待审批',
    'APPROVED': '已通过',
    'REJECTED': '已驳回'
  }
  return map[status] || status
}

async function approveApplication(app, action) {
  try {
    await defenseAPI.approveApplication(app.id, { action: action })
    showToast(action === 'APPROVED' ? '已批准申请' : '已驳回申请', 'success')
    await loadApplications()
    await loadTeams()
  } catch (error) {
    showToast(error?.response?.data?.detail || '操作失败', 'error')
  }
}

async function approveAllApplications() {
  const pendingApps = applications.value.filter(a => a.status === 'PENDING')
  if (pendingApps.length === 0) {
    showToast('没有待审批的申请', 'warning')
    return
  }
  if (!confirm(`确定要一键审批通过所有 ${pendingApps.length} 个申请吗？`)) return

  approvingAll.value = true
  let successCount = 0
  let failCount = 0

  try {
    for (const app of pendingApps) {
      try {
        await defenseAPI.approveApplication(app.id, { action: 'APPROVED' })
        successCount++
      } catch (e) {
        failCount++
        console.error(`审批申请 ${app.id} 失败:`, e)
      }
    }

    if (failCount === 0) {
      showToast(`已成功审批 ${successCount} 个申请`, 'success')
    } else {
      showToast(`成功 ${successCount} 个，失败 ${failCount} 个`, 'warning')
    }

    await loadApplications()
    await loadTeams()
    await loadSchedules()
  } finally {
    approvingAll.value = false
  }
}

function openRejectDialog(app) {
  currentRejectApp.value = app
  rejectReason.value = ''
  showRejectDialog.value = true
}

async function confirmReject() {
  if (!currentRejectApp.value) return
  try {
    await defenseAPI.approveApplication(currentRejectApp.value.id, {
      action: 'REJECTED',
      rejection_reason: rejectReason.value
    })
    showToast('已驳回申请', 'success')
    showRejectDialog.value = false
    currentRejectApp.value = null
    await loadApplications()
  } catch (error) {
    showToast(error?.response?.data?.detail || '操作失败', 'error')
  }
}

function formatDate(date) {
  if (!date) return '-'
  const d = new Date(date)
  return d.toLocaleString('zh-CN')
}

watch(currentClassId, (newId) => {
  if (isStaff.value) {
    loadSchedules()
    // 切换班级时重新加入 Socket 房间
    connect({ classId: newId })
  }
})
</script>

<style scoped>
.defense-page {
  animation: pullIn 0.5s cubic-bezier(0.16, 0.84, 0.44, 1) both;
}

@keyframes pullIn {
  0% { opacity: 0; transform: translateY(24px); }
  60% { opacity: 1; transform: translateY(-4px); }
  100% { opacity: 1; transform: translateY(0); }
}

.defense-header {
  padding: 20px 24px;
}

.no-scrollbar::-webkit-scrollbar {
  display: none;
}

.active-session-card {
  border-left: 5px solid #2563eb;
  background: linear-gradient(135deg, #ffffff 0%, #f8faff 100%);
}

.control-btn:hover {
  background-color: #eff6ff;
  color: #2563eb;
}

.delete-btn-subtle {
  color: #94a3b8;
  transition: all 0.2s;
}

.delete-btn-subtle:hover {
  color: #ef4444;
  background-color: #fef2f2;
}

.draggable-item:active {
  cursor: grabbing;
  transform: scale(1.01);
  z-index: 10;
}

.schedule-card {
  padding: 12px 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  min-width: 200px;
  transition: all 0.2s;
}

.schedule-card:hover {
  border-color: #4f46e5;
}

.schedule-card.active {
  border-color: #4f46e5;
  background: #eef2ff;
}

.schedule-title {
  font-weight: 600;
  margin-bottom: 4px;
}

.schedule-meta {
  font-size: 12px;
  color: #6b7280;
  display: flex;
  gap: 12px;
}

.schedule-status {
  margin-top: 8px;
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  display: inline-block;
}

.schedule-status.DRAFT { background: #f3f4f6; color: #6b7280; }
.schedule-status.PUBLISHED { background: #dbeafe; color: #2563eb; }
.schedule-status.IN_PROGRESS { background: #dcfce7; color: #16a34a; }
.schedule-status.FINISHED { background: #f3f4f6; color: #9ca3af; }

.team-card {
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  transition: all 0.2s;
}

.team-card.current {
  border-color: #4f46e5;
  background: #eef2ff;
}

.team-number {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  background: #4f46e5;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
}

.team-title {
  font-weight: 600;
  margin-bottom: 4px;
}

.team-members {
  font-size: 13px;
  color: #6b7280;
}

.team-score {
  font-size: 18px;
  font-weight: 700;
  color: #4f46e5;
}

.team-status {
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
}

.team-status.PENDING { background: #f3f4f6; color: #6b7280; }
.team-status.PRESENTING { background: #dbeafe; color: #2563eb; }
.team-status.SCORED { background: #fef3c7; color: #d97706; }
.team-status.FINISHED { background: #dcfce7; color: #16a34a; }

.jury-card {
  padding: 12px 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.jury-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #e0e7ff;
  color: #4f46e5;
  display: flex;
  align-items: center;
  justify-content: center;
}

.jury-name {
  font-weight: 600;
}

.jury-meta {
  font-size: 12px;
  color: #6b7280;
}

/* 按钮样式 */
.btn-outline {
  padding: 8px 16px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: white;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-outline:hover {
  border-color: #4f46e5;
  color: #4f46e5;
}

.btn-primary {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  background: #4f46e5;
  color: white;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s;
}

.btn-danger {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  background: #ef4444;
  color: white;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s;
}

.btn-danger:hover {
  background: #dc2626;
}

.btn-primary:hover {
  background: #4338ca;
}

.btn-primary:disabled {
  background: #9ca3af;
  cursor: not-allowed;
}

/* 弹窗样式 */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  border-radius: 12px;
  padding: 24px;
  width: 500px;
  max-height: 80vh;
  overflow-y: auto;
}

.form-input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  font-size: 14px;
}

.form-input:focus {
  outline: none;
  border-color: #4f46e5;
}
</style>
