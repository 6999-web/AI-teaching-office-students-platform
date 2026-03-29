<template>
  <div class="teacher-page">
    <div class="fixed top-4 right-4 z-[60] space-y-2">
      <div v-for="t in toasts" :key="t.id" class="px-4 py-3 rounded shadow text-sm border"
        :class="t.type === 'error' ? 'bg-red-50 text-red-700 border-red-200' : (t.type === 'success' ? 'bg-green-50 text-green-700 border-green-200' : (t.type === 'warning' ? 'bg-yellow-50 text-yellow-700 border-yellow-200' : 'bg-gray-50 text-gray-700 border-gray-200'))">
        {{ t.text }}
      </div>
    </div>

    <!-- 作品列表 -->
    <div class="ui-card">
      <div class="flex items-center justify-between mb-4">
        <h3 class="text-sm font-bold">作品列表</h3>
        <div class="flex items-center space-x-2">
          <!-- 管理员：选择老师（支持模糊搜索） -->
          <div v-if="isAdmin" class="relative">
            <input
              v-model="teacherSearch"
              @input="handleTeacherSearch"
              type="text"
              placeholder="搜索老师..."
              class="px-3 py-2 border border-gray-200 rounded text-sm w-40"
            >
            <select v-model="filterTeacherId" @change="handleTeacherChange" class="absolute left-0 top-0 w-full h-full opacity-0 cursor-pointer">
              <option :value="null">搜索老师...</option>
              <option v-for="teacher in filteredTeachers" :key="teacher.teacher_id" :value="teacher.teacher_id">
                {{ teacher.teacher_name }} ({{ teacher.classes.length }}个班级)
              </option>
            </select>
          </div>
          <button class="btn-outline text-xs" type="button" :disabled="!filterClassId" @click="openCreateDialog">
            <i class="fas fa-plus mr-1"></i>新增作品
          </button>
          <select v-model.number="pageSize" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="10">10/页</option>
            <option :value="20">20/页</option>
            <option :value="50">50/页</option>
          </select>
          <div class="flex items-center border border-gray-200 rounded overflow-hidden">
            <button type="button" class="px-3 py-2 text-sm" :class="currentWorkView === 'INDIVIDUAL' ? 'bg-black text-white' : 'bg-white text-gray-600'" @click="switchWorkView('INDIVIDUAL')">个人作品</button>
            <button type="button" class="px-3 py-2 text-sm" :class="currentWorkView === 'TEAM' ? 'bg-black text-white' : 'bg-white text-gray-600'" @click="switchWorkView('TEAM')">团队作品</button>
          </div>
          <select v-model="filterClassId" class="px-3 py-2 border border-gray-200 rounded text-sm">
            <option :value="null">全部班级</option>
            <option v-for="cls in currentTeacherClasses" :key="cls.class_id" :value="cls.class_id">{{ cls.class_name }}</option>
          </select>
        </div>
      </div>

      <div v-if="currentWorkView === 'INDIVIDUAL'" class="mb-6">
        <div class="font-medium text-gray-800 mb-2">个人作品</div>
        <div class="flex items-center justify-between mb-2">
          <div class="text-xs text-gray-500">已选择 {{ selectedIndividualIds.length }} 条</div>
          <div class="flex items-center space-x-2">
            <button class="btn-outline text-xs" type="button" @click="batchSetSemester('INDIVIDUAL')">设置学期</button>
            <button class="btn-black text-xs" type="button" @click="openImportDialog('excel')">
              <i class="fas fa-file-import mr-1"></i>导入/材料上传
            </button>
            <button class="btn-outline text-xs" type="button" :disabled="loading || loadingWorks" @click="refreshAll">
              {{ (loading || loadingWorks) ? '加载中...' : '刷新' }}
            </button>
            <button class="btn-outline text-xs" type="button" @click="batchDelete('INDIVIDUAL')">批量删除</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm table-fixed">
            <colgroup>
              <col style="width: 44px;">
              <col style="width: 260px;">
              <col style="width: 120px;">
              <col style="width: 96px;">
              <col style="width: 96px;">
              <col style="width: 340px;">
              <col style="width: 100px;">
              <col style="width: 140px;">
              <col style="width: 140px;">
            </colgroup>
            <thead>
              <tr class="border-b">
                <th class="text-left py-3 px-4 font-semibold text-gray-600">
                  <input type="checkbox" :checked="allIndividualSelected" @change="toggleSelectAll('INDIVIDUAL', $event.target.checked)">
                </th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品名称</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">学生名字</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品类型</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">老师名字</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品文件</th>
                <th scope="col" data-col="judge_scores" class="text-left py-3 px-4 font-semibold text-gray-600">期末评分</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">归档学期</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">删除/修改</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="work in pagedIndividualWorks" :key="work.id" class="border-b hover:bg-gray-50">
                <td class="py-3 px-4">
                  <input v-model="selectedIndividualIds" type="checkbox" :value="work.id">
                </td>
                <td class="py-3 px-4 text-gray-700">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.title"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="text"
                  >
                  <span v-else class="block truncate">{{ work.title }}</span>
                </td>
                <td class="py-3 px-4 text-gray-500">{{ work.uploader_name || '-' }}</td>
                <td class="py-3 px-4">
                  <select
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.work_type"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                  >
                    <option value="INDIVIDUAL">个人作业</option>
                    <option value="TEAM">团队作业</option>
                  </select>
                  <span v-else class="bg-blue-100 text-blue-700 px-2 py-1 rounded text-xs">个人作业</span>
                </td>
                <td class="py-3 px-4 text-gray-500">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.teacher_name"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="text"
                    placeholder="指导老师"
                  >
                  <span v-else>{{ work.teacher_name || '-' }}</span>
                </td>
                <td class="py-3 px-4">
                  <div v-if="editingWorkId === work.id" class="space-y-2">
                    <div
                      class="border border-dashed border-gray-300 rounded px-3 py-2 text-xs text-gray-600 hover:bg-gray-50 cursor-pointer"
                      @click="openAttachmentDialog(work)"
                    >
                      <div class="font-medium text-gray-700">点击上传/修改附件</div>
                      <div class="text-[11px] text-gray-500 mt-1">已上传 {{ getWorkAttachments(work).length }} 个</div>
                    </div>
                  </div>
                  <div v-else>
                    <div v-if="getWorkAttachments(work).length > 0" class="flex flex-wrap gap-1">
                      <button
                        v-for="f in getWorkAttachments(work)"
                        :key="f.key"
                        type="button"
                        :title="f.description || f.name"
                        class="inline-flex items-center px-2 py-0.5 rounded text-[11px] border border-gray-200 bg-gray-50 text-gray-700 hover:bg-gray-100"
                        @click="openPreviewFile(f)"
                      >
                        <i :class="f.icon + ' mr-1'" style="font-size: 11px;"></i>
                        <span class="max-w-[160px] truncate">{{ f.name }}</span>
                      </button>
                    </div>
                    <span v-else class="text-gray-500">无</span>
                  </div>
                </td>
                <td data-col="judge_scores" class="py-3 px-4 text-gray-500">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.final_score"
                    class="w-24 px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="number"
                    step="0.01"
                    placeholder="总评分"
                  >
                  <span v-else class="text-gray-700">{{ formatScoreValue(work.final_score) }}</span>
                </td>
                <td class="py-3 px-4">
                  <select
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.archive_semester"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                  >
                    <option value="">-</option>
                    <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
                  </select>
                  <span v-else class="text-gray-500">{{ work.archive_semester || '-' }}</span>
                </td>
                <td class="py-3 px-4 flex space-x-2">
                  <template v-if="editingWorkId === work.id">
                    <button class="btn-black text-xs" type="button" :disabled="inlineSaving" @click="saveInlineEdit(work)">{{ inlineSaving ? '保存中...' : '保存' }}</button>
                    <button class="btn-outline text-xs" type="button" :disabled="inlineSaving" @click="cancelInlineEdit">取消</button>
                  </template>
                  <template v-else>
                    <button class="btn-outline text-xs" type="button" @click="startInlineEdit(work)">修改</button>
                    <button class="btn-outline text-xs" type="button" @click="quickDelete(work.id)">删除</button>
                  </template>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="individualTotalPages > 1" class="flex items-center justify-end mt-2 space-x-2 text-xs text-gray-500">
          <button class="btn-outline text-xs" type="button" :disabled="individualPage <= 1" @click="individualPage -= 1">上一页</button>
          <span>{{ individualPage }}/{{ individualTotalPages }}</span>
          <button class="btn-outline text-xs" type="button" :disabled="individualPage >= individualTotalPages" @click="individualPage += 1">下一页</button>
        </div>
      </div>

      <div v-if="currentWorkView === 'TEAM'">
        <div class="font-medium text-gray-800 mb-2">团队作品</div>
        <div class="flex items-center justify-between mb-2">
          <div class="text-xs text-gray-500">已选择 {{ selectedTeamIds.length }} 条</div>
          <div class="flex items-center space-x-2">
            <button class="btn-outline text-xs" type="button" @click="batchSetSemester('TEAM')">设置学期</button>
            <button class="btn-black text-xs" type="button" @click="openImportDialog('excel')">
              <i class="fas fa-file-import mr-1"></i>导入/材料上传
            </button>
            <button class="btn-outline text-xs" type="button" :disabled="loading || loadingWorks" @click="refreshAll">
              {{ (loading || loadingWorks) ? '加载中...' : '刷新' }}
            </button>
            <button class="btn-outline text-xs" type="button" @click="batchDelete('TEAM')">批量删除</button>
          </div>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm table-fixed">
            <colgroup>
              <col style="width: 44px;">
              <col style="width: 240px;">
              <col style="width: 140px;">
              <col style="width: 240px;">
              <col style="width: 96px;">
              <col style="width: 96px;">
              <col style="width: 340px;">
              <col style="width: 100px;">
              <col style="width: 140px;">
              <col style="width: 140px;">
            </colgroup>
            <thead>
              <tr class="border-b">
                <th class="text-left py-3 px-4 font-semibold text-gray-600">
                  <input type="checkbox" :checked="allTeamSelected" @change="toggleSelectAll('TEAM', $event.target.checked)">
                </th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品名称</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">团队名称</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">团队成员</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品类型</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">老师名字</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">作品文件</th>
                <th scope="col" data-col="judge_scores" class="text-left py-3 px-4 font-semibold text-gray-600">期末评分</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">归档学期</th>
                <th class="text-left py-3 px-4 font-semibold text-gray-600">删除/修改</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="work in pagedTeamWorks" :key="work.id" class="border-b hover:bg-gray-50">
                <td class="py-3 px-4">
                  <input v-model="selectedTeamIds" type="checkbox" :value="work.id">
                </td>
                <td class="py-3 px-4 text-gray-700">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.title"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="text"
                  >
                  <span v-else class="block truncate">{{ work.title }}</span>
                </td>
                <td class="py-3 px-4 text-gray-500">{{ work.team_name || '-' }}</td>
                <td class="py-3 px-4 text-gray-500">
                  <span v-if="work.team_members" class="block truncate">{{ work.team_members }}</span>
                  <span v-else>-</span>
                </td>
                <td class="py-3 px-4">
                  <select
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.work_type"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                  >
                    <option value="INDIVIDUAL">个人作业</option>
                    <option value="TEAM">团队作业</option>
                  </select>
                  <span v-else class="bg-purple-100 text-purple-700 px-2 py-1 rounded text-xs">团队作业</span>
                </td>
                <td class="py-3 px-4 text-gray-500">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.teacher_name"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="text"
                    placeholder="指导老师"
                  >
                  <span v-else>{{ work.teacher_name || '-' }}</span>
                </td>
                <td class="py-3 px-4">
                  <div v-if="editingWorkId === work.id" class="space-y-2">
                    <div
                      class="border border-dashed border-gray-300 rounded px-3 py-2 text-xs text-gray-600 hover:bg-gray-50 cursor-pointer"
                      @click="openAttachmentDialog(work)"
                    >
                      <div class="font-medium text-gray-700">点击上传/修改附件</div>
                      <div class="text-[11px] text-gray-500 mt-1">已上传 {{ getWorkAttachments(work).length }} 个</div>
                    </div>
                  </div>
                  <div v-else>
                    <div v-if="getWorkAttachments(work).length > 0" class="flex flex-wrap gap-1">
                      <button
                        v-for="f in getWorkAttachments(work)"
                        :key="f.key"
                        type="button"
                        :title="f.description || f.name"
                        class="inline-flex items-center px-2 py-0.5 rounded text-[11px] border border-gray-200 bg-gray-50 text-gray-700 hover:bg-gray-100"
                        @click="openPreviewFile(f)"
                      >
                        <i :class="f.icon + ' mr-1'" style="font-size: 11px;"></i>
                        <span class="max-w-[160px] truncate">{{ f.name }}</span>
                      </button>
                    </div>
                    <span v-else class="text-gray-500">无</span>
                  </div>
                </td>
                <td data-col="judge_scores" class="py-3 px-4 text-gray-500">
                  <input
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.final_score"
                    class="w-24 px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                    type="number"
                    step="0.01"
                    placeholder="总评分"
                  >
                  <span v-else class="text-gray-700">{{ formatScoreValue(work.final_score) }}</span>
                </td>
                <td class="py-3 px-4">
                  <select
                    v-if="editingWorkId === work.id"
                    v-model="inlineEditForm.archive_semester"
                    class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white"
                  >
                    <option value="">-</option>
                    <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
                  </select>
                  <span v-else class="text-gray-500">{{ work.archive_semester || '-' }}</span>
                </td>
                <td class="py-3 px-4 flex space-x-2">
                  <template v-if="editingWorkId === work.id">
                    <button class="btn-black text-xs" type="button" :disabled="inlineSaving" @click="saveInlineEdit(work)">{{ inlineSaving ? '保存中...' : '保存' }}</button>
                    <button class="btn-outline text-xs" type="button" :disabled="inlineSaving" @click="cancelInlineEdit">取消</button>
                  </template>
                  <template v-else>
                    <button class="btn-outline text-xs" type="button" @click="startInlineEdit(work)">修改</button>
                    <button class="btn-outline text-xs" type="button" @click="quickDelete(work.id)">删除</button>
                  </template>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="teamTotalPages > 1" class="flex items-center justify-end mt-2 space-x-2 text-xs text-gray-500">
          <button class="btn-outline text-xs" type="button" :disabled="teamPage <= 1" @click="teamPage -= 1">上一页</button>
          <span>{{ teamPage }}/{{ teamTotalPages }}</span>
          <button class="btn-outline text-xs" type="button" :disabled="teamPage >= teamTotalPages" @click="teamPage += 1">下一页</button>
        </div>
      </div>

      <div v-if="currentWorkCount === 0 && !loadingWorks" class="text-center py-10 text-gray-400 text-sm">
        <i class="fas fa-inbox text-2xl mb-2"></i>
        <p>暂无作品数据</p>
      </div>
    </div>

    <teleport to="body">
    <div v-if="showBatchSemesterDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeBatchSemesterDialog">
      <div class="bg-white rounded-lg w-[420px] p-6">
        <h3 class="text-lg font-bold mb-4">批量设置学期</h3>
        <div class="space-y-4">
          <div class="text-xs text-gray-500">已选择 {{ batchSemesterSelectedCount }} 条</div>
          <div>
            <label class="block text-sm font-medium mb-2">归档学期</label>
            <select v-model="batchSemesterValue" class="w-full px-3 py-2 border rounded text-sm">
              <option value="">请选择学期</option>
              <option value="__CLEAR__">清空学期</option>
              <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
            </select>
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" :disabled="applyingBatchSemester" @click="closeBatchSemesterDialog">取消</button>
          <button class="btn-black text-sm" type="button" :disabled="applyingBatchSemester || !batchSemesterValue" @click="applyBatchSemester">
            {{ applyingBatchSemester ? '处理中...' : '确认' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showConfirmDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="onConfirmResult(false)">
      <div class="bg-white rounded-lg w-[420px] p-6">
        <h3 class="text-lg font-bold mb-3">{{ confirmTitle }}</h3>
        <div class="text-sm text-gray-600 whitespace-pre-line">{{ confirmMessage }}</div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" :disabled="confirming" @click="onConfirmResult(false)">{{ confirmCancelText }}</button>
          <button class="btn-black text-sm" type="button" :disabled="confirming" @click="onConfirmResult(true)">{{ confirmOkText }}</button>
        </div>
      </div>
    </div>

    <div v-if="showAttachmentDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeAttachmentDialog">
      <div class="bg-white rounded-lg w-[760px] p-6 relative">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">上传附件</h3>
          <button class="text-gray-400 hover:text-gray-600 text-lg leading-none" type="button" :disabled="attachmentUploading" @click="closeAttachmentDialog">×</button>
        </div>
        <div class="text-xs text-gray-500 mb-3">附件会保存到“其他附件”，支持多个文件。</div>

        <div class="border rounded overflow-hidden">
          <div class="grid grid-cols-3 bg-gray-50 text-xs text-gray-600 px-3 py-2">
            <div class="font-medium">类型</div>
            <div class="font-medium">文件</div>
            <div class="font-medium text-right">删除</div>
          </div>
          <div class="divide-y">
            <div v-for="item in attachmentDisplayRows" :key="item.key" class="grid grid-cols-3 gap-2 px-3 py-2 items-start">
              <div class="text-xs text-gray-700 truncate">{{ item.type }}</div>
                <div>
                  <a :href="buildFileUrl(item.path)" target="_blank" class="text-xs text-blue-600 hover:underline">
                    {{ item.name || getFileName(item.path) }}
                  </a>
                </div>
              <div class="flex justify-end">
                <button
                  class="btn-outline text-[11px]"
                  type="button"
                  :disabled="attachmentUploading || attachmentUpdating"
                  @click="item.kind === 'primary' ? clearAttachmentField(item.field) : removeExistingAttachment(item.idx)"
                >
                  删除
                </button>
              </div>
            </div>
            <div v-for="(r, idx) in attachmentRows" :key="idx" class="grid grid-cols-3 gap-2 px-3 py-2 items-start">
              <div>
                <select v-model="r.title" class="w-full px-2 py-1 border border-gray-200 rounded text-xs bg-white">
                  <option value="">请选择</option>
                  <option value="PPT">PPT</option>
                  <option value="Word">Word</option>
                  <option value="视频">视频</option>
                  <option value="代码">代码</option>
                  <option value="附件">附件</option>
                </select>
              </div>
              <div>
                <input class="w-full text-xs" type="file" @change="e => onAttachmentFileChange(e, idx)">
                <div v-if="r.fileName" class="text-[11px] text-gray-500 truncate pr-2 mt-1">{{ r.fileName }}</div>
              </div>
              <div class="flex justify-end">
                <button class="btn-outline text-[11px]" type="button" :disabled="attachmentUploading" @click="removeAttachmentRow(idx)">删除</button>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 flex justify-between items-center">
          <button class="btn-outline text-sm" type="button" :disabled="attachmentUploading" @click="addAttachmentRow">新增一行</button>
          <div class="flex space-x-2">
            <button class="btn-outline text-sm" type="button" :disabled="attachmentUploading" @click="closeAttachmentDialog">取消</button>
            <button class="btn-black text-sm" type="button" :disabled="attachmentUploading" @click="submitAttachments">
              {{ attachmentUploading ? '上传中...' : '开始上传' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showPreviewDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closePreviewDialog">
      <div class="bg-white rounded-lg w-[920px] max-w-[95vw] p-6">
        <div class="flex items-center justify-between mb-3">
          <div class="text-lg font-bold truncate">{{ previewName || '文件预览' }}</div>
          <button class="btn-outline text-sm" type="button" @click="closePreviewDialog">关闭</button>
        </div>
        <div class="border rounded bg-gray-50 h-[60vh] overflow-hidden">
          <img v-if="previewKind === 'image'" :src="previewUrl" class="w-full h-full object-contain bg-black">
          <iframe v-else-if="previewKind === 'pdf'" :src="previewUrl" class="w-full h-full"></iframe>
          <iframe v-else-if="previewKind === 'office' && previewOfficeAvailable" :src="previewOfficeUrl" class="w-full h-full"></iframe>
          <iframe v-else-if="previewKind === 'office' && previewLocalOfficeUrl" :src="previewLocalOfficeUrl" class="w-full h-full"></iframe>
          <video v-else-if="previewKind === 'video'" :src="previewUrl" class="w-full h-full bg-black" controls></video>
          <div v-else-if="previewKind === 'office'" class="h-full flex items-center justify-center text-sm text-gray-500">预览转换不可用，请下载查看</div>
          <div v-else class="h-full flex items-center justify-center text-sm text-gray-500">暂不支持预览，请下载查看</div>
        </div>
        <div class="mt-4 flex justify-end space-x-2">
          <a class="btn-outline text-sm" :href="previewUrl" target="_blank">新窗口打开</a>
          <a class="btn-black text-sm" :href="previewUrl" :download="previewName || 'download'">下载</a>
        </div>
      </div>
    </div>

    <!-- 归档弹窗 -->
    <div v-if="showArchiveDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showArchiveDialog = false">
      <div class="bg-white rounded-lg w-[480px] p-6">
        <h3 class="text-lg font-bold mb-4">批量归档 - {{ selectedClass?.class_name }}</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">归档学期 <span class="text-red-500">*</span></label>
            <select v-model="archiveForm.archive_semester" class="w-full px-3 py-2 border rounded text-sm">
              <option value="">请选择学期</option>
              <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">作品类型筛选</label>
            <select v-model="archiveForm.work_type" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">全部作品</option>
              <option value="INDIVIDUAL">仅个人作业</option>
              <option value="TEAM">仅团队作业</option>
            </select>
          </div>
          <div class="bg-gray-50 p-3 rounded text-xs text-gray-600">
            <p>当前班级共有 {{ selectedClass?.total_works }} 个作品</p>
            <p>其中已归档 {{ selectedClass?.archived_works }} 个</p>
          </div>
        </div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" @click="showArchiveDialog = false">取消</button>
          <button class="btn-black text-sm" :disabled="archiving || !archiveForm.archive_semester" @click="doArchive">
            {{ archiving ? '归档中...' : '确认归档' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 导入/材料上传弹窗 -->
    <div v-if="showImportDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showImportDialog = false">
      <div class="bg-white rounded-lg w-[560px] p-6">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-bold">{{ importTab === 'excel' ? '从Excel导入历史材料' : '材料上传归档' }}</h3>
        </div>
        <div class="flex items-center space-x-2 mb-4">
          <button class="btn-outline text-xs" type="button" :class="importTab === 'excel' ? 'bg-black text-white border-black' : ''" @click="importTab = 'excel'">Excel导入</button>
          <button class="btn-outline text-xs" type="button" :class="importTab === 'material' ? 'bg-black text-white border-black' : ''" @click="importTab = 'material'">材料上传</button>
        </div>
        <div v-if="importTab === 'excel'" class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">选择班级 <span class="text-red-500">*</span></label>
            <select v-model="importForm.class_id" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择班级</option>
              <option v-for="cls in currentTeacherClasses" :key="cls.class_id" :value="cls.class_id">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">归档学期 <span class="text-red-500">*</span></label>
            <select v-model="importForm.archive_semester" class="w-full px-3 py-2 border rounded text-sm">
              <option value="">请选择学期</option>
              <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">选择Excel文件 <span class="text-red-500">*</span></label>
            <input type="file" accept=".xlsx,.xls" @change="handleFileChange" class="w-full px-3 py-2 border rounded text-sm">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">选择材料Zip（可选）</label>
            <input type="file" accept=".zip" @change="handleZipChange" class="w-full px-3 py-2 border rounded text-sm">
            <p class="mt-1 text-[11px] text-gray-400">Zip里放Word/PPT/视频等原文件，文件名需与Excel单元格一致（可在子文件夹内）。</p>
          </div>
          <div class="bg-blue-50 p-3 rounded text-xs text-blue-700">
            <p class="font-medium mb-1">Excel格式要求：</p>
            <p>团队作品表：主题、班组、组长姓名、WORD附件、PPT附件、其他附件</p>
            <p>个人作品表：报告主题、姓名、学号、WORD附件</p>
          </div>
          <div class="mt-6 flex justify-end space-x-2">
            <button class="btn-outline text-sm" @click="showImportDialog = false">取消</button>
            <button class="btn-black text-sm" :disabled="importing || !importForm.file || !importForm.class_id || !importForm.archive_semester" @click="doImport">
              {{ importing ? '导入中...' : '开始导入' }}
            </button>
          </div>
        </div>
        <div v-else class="space-y-4">
          <div>
            <label class="block text-sm font-medium mb-2">选择班级</label>
            <select v-model="materialForm.class_id" class="w-full px-3 py-2 border rounded text-sm">
              <option :value="null">请选择班级</option>
              <option v-for="cls in currentTeacherClasses" :key="cls.class_id" :value="cls.class_id">{{ cls.class_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">归档学期</label>
            <select v-model="materialForm.archive_semester" class="w-full px-3 py-2 border rounded text-sm">
              <option value="">请选择学期</option>
              <option v-for="s in semesters" :key="s.id" :value="s.name">{{ s.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">PPT压缩包（可选）</label>
            <input type="file" accept=".zip" @change="e => materialForm.ppt_zip = e.target.files[0]" class="w-full px-3 py-2 border rounded text-sm">
            <p class="mt-1 text-[11px] text-gray-400">Zip内文件名需包含学号、姓名或"第X组"以自动识别归属</p>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">Word压缩包（可选）</label>
            <input type="file" accept=".zip" @change="e => materialForm.doc_zip = e.target.files[0]" class="w-full px-3 py-2 border rounded text-sm">
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">其他附件压缩包（可选）</label>
            <input type="file" accept=".zip" @change="e => materialForm.other_zip = e.target.files[0]" class="w-full px-3 py-2 border rounded text-sm">
          </div>
          <div class="bg-yellow-50 p-3 rounded text-xs text-yellow-700">
            <p class="font-medium mb-1">识别规则：</p>
            <p>1. 文件名包含8-10位学号 → 识别为个人作品</p>
            <p>2. 文件名包含"第X组" → 识别为团队作品</p>
            <p>3. 文件名包含学生姓名 → 识别为个人作品</p>
            <p>4. 未能识别的材料将置顶标红，教师可手动修改</p>
          </div>
          <div class="mt-6 flex justify-end space-x-2">
            <button class="btn-outline text-sm" @click="showImportDialog = false">取消</button>
            <button class="btn-black text-sm" :disabled="materialImporting" @click="doRecognizeMaterials">
              {{ materialImporting ? '识别中...' : '开始识别' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 识别结果对话框 -->
    <div v-if="showRecognizeResultDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="showRecognizeResultDialog = false">
      <div class="bg-white rounded-lg w-[800px] max-h-[80vh] p-6 overflow-hidden flex flex-col">
        <h3 class="text-lg font-bold mb-4">材料识别结果</h3>
        <div class="flex-1 overflow-y-auto space-y-4">
          <!-- 未能识别的材料（置顶标红） -->
          <div v-if="editingMaterials.length > 0">
            <h4 class="text-sm font-medium text-red-600 mb-2">未能识别的材料（需手动指定归属）</h4>
            <div class="space-y-2">
              <div v-for="(item, idx) in editingMaterials" :key="'unrec-' + idx" class="flex items-center gap-2 p-2 bg-red-50 border border-red-200 rounded">
                <span class="text-sm text-red-600 flex-shrink-0 w-48 truncate">{{ item.file_name }}</span>
                <input v-model="item.__name_value" :list="`name-suggest-${idx}`" class="px-2 py-1 border rounded text-xs flex-1" type="text" placeholder="姓名/团队" @input="e => onExcelSearch(item, e.target.value)">
                <datalist :id="`name-suggest-${idx}`">
                  <option v-for="opt in item.__name_suggestions" :key="opt" :value="opt"></option>
                </datalist>
              </div>
            </div>
          </div>
          <!-- 成功识别的材料 -->
          <div>
            <h4 class="text-sm font-medium text-green-600 mb-2">成功识别的材料（{{ recognizeResults.success.length }}个）</h4>
            <div class="grid grid-cols-2 gap-2 max-h-48 overflow-y-auto">
              <div v-for="(item, idx) in recognizeResults.success" :key="'succ-' + idx" class="flex items-center gap-2 p-2 bg-green-50 border border-green-200 rounded text-xs">
                <span class="truncate flex-1">{{ item.file_name }}</span>
                <span class="text-green-600 whitespace-nowrap">
                  {{ item.recognized_type === 'INDIVIDUAL' ? '个人: ' + item.user_name : '团队: ' + item.team_name }}
                </span>
              </div>
            </div>
          </div>
        </div>
        <div v-if="showUploadProgress" class="mt-4 mb-2">
          <div class="flex justify-between text-xs text-gray-600 mb-1">
            <span>正在上传材料到云端...</span>
            <span>已上传 {{ uploadProgress.current }} / {{ uploadProgress.total }} 个文件</span>
          </div>
          <div class="w-full bg-gray-200 rounded-full h-2">
            <div class="bg-blue-600 h-2 rounded-full transition-all duration-300" :style="{ width: (uploadProgress.current / uploadProgress.total * 100) + '%' }"></div>
          </div>
        </div>
        <div class="mt-4 flex justify-end space-x-2">
          <button class="btn-outline text-sm" :disabled="materialImporting" @click="showRecognizeResultDialog = false">取消</button>
          <button class="btn-black text-sm" :disabled="materialImporting" @click="doConfirmMaterials">
            {{ materialImporting ? '保存中...' : '确认保存' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showManageDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="closeManageDialog">
      <div class="bg-white rounded-lg w-[640px] p-6">
        <h3 class="text-lg font-bold mb-4">材料管理</h3>
        <div v-if="!selectedWork" class="text-sm text-gray-400">加载中...</div>
        <div v-else class="space-y-4">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-sm font-medium mb-2">作品标题</label>
              <input v-model="editWorkForm.title" class="w-full px-3 py-2 border rounded text-sm">
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">作品类型</label>
              <select v-model="editWorkForm.work_type" class="w-full px-3 py-2 border rounded text-sm">
                <option value="INDIVIDUAL">个人作业</option>
                <option value="TEAM">团队作业</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">归档学期</label>
              <input v-model="editWorkForm.archive_semester" class="w-full px-3 py-2 border rounded text-sm">
            </div>
            <div>
              <label class="block text-sm font-medium mb-2">归档状态</label>
              <select v-model="editWorkForm.is_archived" class="w-full px-3 py-2 border rounded text-sm">
                <option :value="true">已归档</option>
                <option :value="false">未归档</option>
              </select>
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium mb-2">描述</label>
            <textarea v-model="editWorkForm.description" rows="3" class="w-full px-3 py-2 border rounded text-sm"></textarea>
          </div>

          <div class="grid grid-cols-2 gap-3 text-sm">
            <div class="p-3 border rounded">
              <div class="font-medium mb-2">当前材料</div>
              <div class="space-y-2 text-xs text-gray-600">
                <div class="flex items-center justify-between">
                  <span class="truncate pr-2">Word：{{ selectedWork.doc_url || '-' }}</span>
                  <button class="btn-outline text-[11px]" type="button" :disabled="!selectedWork.doc_url" @click="clearField('doc_url')">清空</button>
                </div>
                <div class="flex items-center justify-between">
                  <span class="truncate pr-2">PPT：{{ selectedWork.ppt_url || '-' }}</span>
                  <button class="btn-outline text-[11px]" type="button" :disabled="!selectedWork.ppt_url" @click="clearField('ppt_url')">清空</button>
                </div>
                <div class="flex items-center justify-between">
                  <span class="truncate pr-2">视频：{{ selectedWork.video_url || '-' }}</span>
                  <button class="btn-outline text-[11px]" type="button" :disabled="!selectedWork.video_url" @click="clearField('video_url')">清空</button>
                </div>
                <div class="flex items-center justify-between">
                  <span class="truncate pr-2">代码包：{{ selectedWork.code_url || '-' }}</span>
                  <button class="btn-outline text-[11px]" type="button" :disabled="!selectedWork.code_url" @click="clearField('code_url')">清空</button>
                </div>
                <div class="flex items-center justify-between">
                  <span class="truncate pr-2">其他：{{ otherFileCount }} 个</span>
                  <button class="btn-outline text-[11px]" type="button" :disabled="otherFileCount === 0" @click="clearOtherFiles">清空</button>
                </div>
              </div>
            </div>
            <div class="p-3 border rounded">
              <div class="font-medium mb-2">上传/替换</div>
              <div class="space-y-2">
                <input type="file" accept=".doc,.docx" @change="e => onManageFileChange(e, 'doc_file')" class="w-full text-xs">
                <input type="file" accept=".ppt,.pptx" @change="e => onManageFileChange(e, 'ppt_file')" class="w-full text-xs">
                <input type="file" accept="video/*" @change="e => onManageFileChange(e, 'video_file')" class="w-full text-xs">
                <input type="file" accept=".zip,.rar,.7z" @change="e => onManageFileChange(e, 'code_file')" class="w-full text-xs">
                <input type="file" multiple @change="e => onManageFileChange(e, 'other_files')" class="w-full text-xs">
                <button class="btn-black text-xs w-full" type="button" :disabled="savingWork || !hasManageUploads" @click="uploadMaterials">
                  {{ savingWork ? '处理中...' : '上传材料' }}
                </button>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-6 flex justify-between items-center">
          <button v-if="manageMode === 'edit'" class="btn-outline text-sm" type="button" :disabled="savingWork" @click="deleteSelectedWork">删除作品</button>
          <div v-else></div>
          <div class="flex space-x-2">
            <button class="btn-outline text-sm" type="button" :disabled="savingWork" @click="closeManageDialog">取消</button>
            <button class="btn-black text-sm" type="button" :disabled="savingWork" @click="saveWork">{{ manageMode === 'create' ? '创建作品' : '保存修改' }}</button>
          </div>
        </div>
      </div>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, computed } from 'vue'
import { archiveAPI } from '@/api'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()

const toasts = ref([])
function notify(text, type = 'info') {
  const id = `${Date.now()}_${Math.random().toString(16).slice(2)}`
  toasts.value.push({ id, text, type })
  window.setTimeout(() => {
    toasts.value = toasts.value.filter(x => x.id !== id)
  }, 2500)
}

const showConfirmDialog = ref(false)
const confirmTitle = ref('提示')
const confirmMessage = ref('')
const confirmOkText = ref('确定')
const confirmCancelText = ref('取消')
const confirming = ref(false)
let _confirmResolve = null

function uiConfirm(message, opts = {}) {
  confirmTitle.value = opts.title || '提示'
  confirmMessage.value = message || ''
  confirmOkText.value = opts.okText || '确定'
  confirmCancelText.value = opts.cancelText || '取消'
  confirming.value = false
  showConfirmDialog.value = true
  return new Promise(resolve => {
    _confirmResolve = resolve
  })
}

function onConfirmResult(result) {
  if (!showConfirmDialog.value) return
  showConfirmDialog.value = false
  const resolve = _confirmResolve
  _confirmResolve = null
  if (typeof resolve === 'function') resolve(!!result)
}

const loading = ref(false)
const loadingWorks = ref(false)
const classStatus = ref([])
const teacherClasses = ref([])
const individualWorks = ref([])
const teamWorks = ref([])
const semesters = ref([])

const filterTeacherId = ref(null)
const filterClassId = ref(null)
const currentWorkView = ref('INDIVIDUAL')
const teacherSearch = ref('')

const filteredTeachers = computed(() => {
  if (!teacherSearch.value) return teacherClasses.value
  const keyword = teacherSearch.value.toLowerCase()
  return teacherClasses.value.filter(t => 
    t.teacher_name.toLowerCase().includes(keyword)
  )
})

const isAdmin = computed(() => {
  const role = userStore.currentRole || userStore.userInfo?.role
  return role === 'ADMIN' || role === 'admin'
})

const currentTeacherClasses = computed(() => {
  // 搜索时显示所有匹配的班级
  if (teacherSearch.value) {
    return filteredTeachers.value.flatMap(t => t.classes || [])
  }
  if (isAdmin.value && filterTeacherId.value) {
    const teacher = teacherClasses.value.find(t => t.teacher_id === filterTeacherId.value)
    return teacher?.classes || []
  }
  return classStatus.value
})

const pageSize = ref(10)
const individualPage = ref(1)
const teamPage = ref(1)

const showArchiveDialog = ref(false)
const selectedClass = ref(null)
const archiving = ref(false)
const archiveForm = ref({
  archive_semester: '',
  work_type: null
})

const showImportDialog = ref(false)
const importTab = ref('excel')
const importing = ref(false)
const importForm = ref({
  class_id: null,
  archive_semester: '',
  file: null,
  materials_zip: null
})

// 材料上传相关状态
const materialImporting = ref(false)
const uploadProgress = ref({ current: 0, total: 0 })
const showUploadProgress = ref(false)
const materialForm = ref({
  class_id: null,
  archive_semester: '',
  ppt_zip: null,
  doc_zip: null,
  other_zip: null
})
const showRecognizeResultDialog = ref(false)
const recognizeResults = ref({ success: [], unrecognized: [] })
const editingMaterials = ref([])  // 用于编辑未能识别的材料

function getDefaultSemesterValue() {
  const current = semesters.value.find(s => s.is_current)
  if (current?.name) return current.name
  return semesters.value[0]?.name || ''
}

function openImportDialog(tab = 'excel') {
  importTab.value = tab
  showImportDialog.value = true
  if (!importForm.value.class_id && filterClassId.value) {
    importForm.value.class_id = filterClassId.value
  }
  if (!materialForm.value.class_id && filterClassId.value) {
    materialForm.value.class_id = filterClassId.value
  }
  const defaultSemester = getDefaultSemesterValue()
  if (!importForm.value.archive_semester && defaultSemester) {
    importForm.value.archive_semester = defaultSemester
  }
  if (!materialForm.value.archive_semester && defaultSemester) {
    materialForm.value.archive_semester = defaultSemester
  }
}

// 获取班级学生和团队列表（用于归属选择）
const classStudents = ref([])
const classTeams = ref([])

const showManageDialog = ref(false)
const manageMode = ref('edit')
const selectedWork = ref(null)
const savingWork = ref(false)
const showBatchSemesterDialog = ref(false)
const batchSemesterType = ref('INDIVIDUAL')
const batchSemesterValue = ref('')
const applyingBatchSemester = ref(false)
const editWorkForm = ref({
  title: '',
  work_type: 'INDIVIDUAL',
  is_archived: true,
  archive_semester: '',
  description: ''
})
const manageUploads = ref({
  doc_file: null,
  ppt_file: null,
  video_file: null,
  code_file: null,
  other_files: []
})

const otherFileCount = computed(() => {
  try {
    const arr = JSON.parse(selectedWork.value?.other_files || '[]')
    return Array.isArray(arr) ? arr.length : 0
  } catch {
    return 0
  }
})

const hasManageUploads = computed(() => {
  return !!(manageUploads.value.doc_file || manageUploads.value.ppt_file || manageUploads.value.video_file || manageUploads.value.code_file || (manageUploads.value.other_files && manageUploads.value.other_files.length > 0))
})

const selectedIndividualIds = ref([])
const selectedTeamIds = ref([])

const editingWorkId = ref(null)
const inlineSaving = ref(false)
const inlineEditForm = ref({
  title: '',
  archive_semester: '',
  work_type: 'INDIVIDUAL',
  file_url: '',
  ppt_url: '',
  doc_url: '',
  video_url: '',
  code_url: '',
  teacher_name: '',
  final_score: ''
})

const showAttachmentDialog = ref(false)
const attachmentUploading = ref(false)
const attachmentUpdating = ref(false)
const attachmentWork = ref(null)
const attachmentRows = ref([])
const existingAttachments = ref([])
const showPreviewDialog = ref(false)
const previewFile = ref(null)

function startInlineEdit(work) {
  if (!work?.id) return
  editingWorkId.value = work.id
  inlineEditForm.value = {
    title: work.title || '',
    archive_semester: work.archive_semester || '',
    work_type: work.work_type || 'INDIVIDUAL',
    file_url: work.file_url || '',
    ppt_url: work.ppt_url || '',
    doc_url: work.doc_url || '',
    video_url: work.video_url || '',
    code_url: work.code_url || '',
    teacher_name: work.teacher_name || '',
    final_score: work.final_score ?? ''
  }
}

function cancelInlineEdit() {
  editingWorkId.value = null
  inlineSaving.value = false
  inlineEditForm.value = {
    title: '',
    archive_semester: '',
    work_type: 'INDIVIDUAL',
    file_url: '',
    ppt_url: '',
    doc_url: '',
    video_url: '',
    code_url: '',
    teacher_name: '',
    final_score: ''
  }
}

function normalizeInlineText(value) {
  const text = String(value ?? '').trim()
  return text ? text : null
}

function normalizeInlineScore(value) {
  const text = String(value ?? '').trim()
  if (!text) return null
  const num = Number(text)
  return Number.isNaN(num) ? null : num
}

async function saveInlineEdit(work) {
  if (inlineSaving.value) return
  if (!work?.id || editingWorkId.value !== work.id) return

  const title = String(inlineEditForm.value.title || '').trim()
  if (!title) {
    notify('标题不能为空', 'warning')
    return
  }

  const finalScore = normalizeInlineScore(inlineEditForm.value.final_score)

  inlineSaving.value = true
  try {
    await archiveAPI.updateWork(work.id, {
      title,
      work_type: inlineEditForm.value.work_type,
      archive_semester: inlineEditForm.value.archive_semester,
      file_url: inlineEditForm.value.file_url,
      doc_url: inlineEditForm.value.doc_url,
      ppt_url: inlineEditForm.value.ppt_url,
      video_url: inlineEditForm.value.video_url,
      code_url: inlineEditForm.value.code_url,
      teacher_name: normalizeInlineText(inlineEditForm.value.teacher_name),
      final_score: finalScore
    })
    cancelInlineEdit()
    await loadWorks()
    notify('保存成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '保存失败', 'error')
  } finally {
    inlineSaving.value = false
  }
}

function parseOtherFiles(raw) {
  try {
    const arr = JSON.parse(raw || '[]')
    if (!Array.isArray(arr)) return []
    return arr
  } catch {
    return []
  }
}

function normalizeOtherFiles(raw) {
  const arr = parseOtherFiles(raw)
  const result = []
  arr.forEach(item => {
    if (typeof item === 'string') {
      const path = String(item || '').trim()
      if (path) result.push({ path, title: '', description: '' })
      return
    }
    if (item && typeof item === 'object') {
      const path = String(item.path || '').trim()
      if (!path) return
      result.push({
        path,
        title: String(item.title || ''),
        description: String(item.description || '')
      })
    }
  })
  return result
}

function getWorkOtherCount(work) {
  return normalizeOtherFiles(work?.other_files).length
}

function openAttachmentDialog(work) {
  attachmentWork.value = work || null
  attachmentRows.value = [{ title: '', description: '', file: null, fileName: '' }]
  existingAttachments.value = normalizeOtherFiles(work?.other_files)
  attachmentUploading.value = false
  showAttachmentDialog.value = true
}

function closeAttachmentDialog() {
  if (attachmentUploading.value) return
  showAttachmentDialog.value = false
  attachmentWork.value = null
  attachmentRows.value = []
  existingAttachments.value = []
}

function closePreviewDialog() {
  showPreviewDialog.value = false
  previewFile.value = null
}

function addAttachmentRow() {
  attachmentRows.value.push({ title: '', description: '', file: null, fileName: '' })
}

function removeAttachmentRow(idx) {
  if (attachmentUploading.value) return
  attachmentRows.value.splice(idx, 1)
  if (attachmentRows.value.length === 0) {
    attachmentRows.value = [{ title: '', description: '', file: null, fileName: '' }]
  }
}

function onAttachmentFileChange(e, idx) {
  const file = e?.target?.files?.[0] || null
  const row = attachmentRows.value[idx]
  if (!row) return
  row.file = file
  row.fileName = file?.name || ''
  if (!row.title && file?.name) {
    row.title = inferAttachmentTypeByName(file.name)
  }
  if (!row.description && file?.name) {
    row.description = file.name
  }
}

function inferAttachmentTypeByName(name) {
  const ext = String(name || '').split('?')[0].toLowerCase()
  const suffix = ext.includes('.') ? ext.split('.').pop() : ''
  if (['ppt', 'pptx'].includes(suffix)) return 'PPT'
  if (['doc', 'docx'].includes(suffix)) return 'Word'
  if (['mp4', 'webm', 'ogg', 'mov', 'm4v'].includes(suffix)) return '视频'
  if (['zip', 'rar', '7z'].includes(suffix)) return '代码'
  return '附件'
}

async function submitAttachments() {
  if (attachmentUploading.value) return
  const work = attachmentWork.value
  if (!work?.id) {
    notify('未选择作品', 'warning')
    return
  }

  const rows = attachmentRows.value || []
  const files = rows.map(r => r?.file).filter(Boolean)
  if (files.length === 0) {
    notify('请选择要上传的文件', 'warning')
    return
  }

  const before = normalizeOtherFiles(work.other_files)
  const beforeSet = new Set(before.map(x => x.path))

  attachmentUploading.value = true
  try {
    const uploadRes = await archiveAPI.uploadWorkMaterials(work.id, { other_files: files })
    const after = normalizeOtherFiles(uploadRes?.other_files)
    const newItems = after.filter(x => x.path && !beforeSet.has(x.path))

    let cursor = 0
    const merged = after.map(item => ({ ...item }))
    merged.forEach(item => {
      if (cursor >= rows.length) return
      if (!newItems.find(x => x.path === item.path)) return
      const row = rows[cursor]
      const title = String(row?.title || '').trim()
      const description = String(row?.description || '').trim()
      if (title) item.title = title
      if (description) item.description = description
      cursor += 1
    })

    await archiveAPI.updateWork(work.id, { other_files: merged })
    closeAttachmentDialog()
    await loadWorks()
    notify('附件上传成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '附件上传失败', 'error')
  } finally {
    attachmentUploading.value = false
  }
}

const attachmentPrimaryFiles = computed(() => {
  const work = attachmentWork.value
  if (!work) return []
  return [
    { key: 'doc_url', label: 'Word', path: work.doc_url },
    { key: 'ppt_url', label: 'PPT', path: work.ppt_url },
    { key: 'video_url', label: '视频', path: work.video_url },
    { key: 'code_url', label: '代码包', path: work.code_url }
  ].filter(item => item.path)
})

const attachmentDisplayRows = computed(() => {
  const primary = attachmentPrimaryFiles.value.map(item => ({
    key: `primary:${item.key}`,
    kind: 'primary',
    type: item.label,
    path: item.path,
    field: item.key,
    name: ''
  }))
  const others = (existingAttachments.value || []).map((item, idx) => ({
    key: `other:${idx}:${item.path}`,
    kind: 'other',
    type: item.title || '附件',
    path: item.path,
    idx,
    name: item.description || ''
  }))
  return [...primary, ...others]
})

async function clearAttachmentField(field) {
  if (attachmentUploading.value || attachmentUpdating.value) return
  const work = attachmentWork.value
  if (!work?.id) return
  attachmentUpdating.value = true
  try {
    const payload = {}
    payload[field] = ''
    const res = await archiveAPI.updateWork(work.id, payload)
    attachmentWork.value = res
    existingAttachments.value = normalizeOtherFiles(res?.other_files)
    await loadWorks()
    notify('已清空', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '操作失败', 'error')
  } finally {
    attachmentUpdating.value = false
  }
}

async function removeExistingAttachment(idx) {
  if (attachmentUploading.value || attachmentUpdating.value) return
  const work = attachmentWork.value
  if (!work?.id) return
  const list = existingAttachments.value || []
  const next = list.filter((_, i) => i !== idx)
  attachmentUpdating.value = true
  try {
    const res = await archiveAPI.updateWork(work.id, { other_files: next })
    attachmentWork.value = res
    existingAttachments.value = normalizeOtherFiles(res?.other_files)
    await loadWorks()
    notify('已删除', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '操作失败', 'error')
  } finally {
    attachmentUpdating.value = false
  }
}

const allIndividualSelected = computed(() => {
  const list = individualWorks.value || []
  const start = (individualPage.value - 1) * pageSize.value
  const pageList = list.slice(start, start + pageSize.value)
  return pageList.length > 0 && pageList.every(w => selectedIndividualIds.value.includes(w.id))
})

const allTeamSelected = computed(() => {
  const list = teamWorks.value || []
  const start = (teamPage.value - 1) * pageSize.value
  const pageList = list.slice(start, start + pageSize.value)
  return pageList.length > 0 && pageList.every(w => selectedTeamIds.value.includes(w.id))
})

const individualTotalPages = computed(() => {
  const total = individualWorks.value?.length || 0
  return Math.max(1, Math.ceil(total / pageSize.value))
})

const teamTotalPages = computed(() => {
  const total = teamWorks.value?.length || 0
  return Math.max(1, Math.ceil(total / pageSize.value))
})

const pagedIndividualWorks = computed(() => {
  const list = individualWorks.value || []
  const start = (individualPage.value - 1) * pageSize.value
  return list.slice(start, start + pageSize.value)
})

const pagedTeamWorks = computed(() => {
  const list = teamWorks.value || []
  const start = (teamPage.value - 1) * pageSize.value
  return list.slice(start, start + pageSize.value)
})

const batchSemesterSelectedCount = computed(() => {
  const ids = batchSemesterType.value === 'TEAM' ? selectedTeamIds.value : selectedIndividualIds.value
  return Array.isArray(ids) ? ids.length : 0
})

const currentWorkCount = computed(() => {
  return currentWorkView.value === 'TEAM' ? (teamWorks.value?.length || 0) : (individualWorks.value?.length || 0)
})

onMounted(async () => {
  await Promise.all([loadClassStatus(), loadSemesters()])
})

watch([filterClassId, currentWorkView], () => {
  individualPage.value = 1
  teamPage.value = 1
  loadWorks()
})

watch(pageSize, () => {
  individualPage.value = 1
  teamPage.value = 1
})

watch(individualTotalPages, () => {
  if (individualPage.value > individualTotalPages.value) individualPage.value = individualTotalPages.value
})

watch(teamTotalPages, () => {
  if (teamPage.value > teamTotalPages.value) teamPage.value = teamTotalPages.value
})

async function loadClassStatus() {
  loading.value = true
  try {
    // 管理员加载所有老师的班级信息
    if (isAdmin.value) {
      const res = await archiveAPI.getTeacherClasses()
      teacherClasses.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
      // 默认选择第一个老师的班级
      if (teacherClasses.value.length > 0) {
        filterTeacherId.value = teacherClasses.value[0].teacher_id
        classStatus.value = teacherClasses.value[0].classes || []
      }
    } else {
      // 教师只加载自己的班级
      const res = await archiveAPI.getClassStatus()
      classStatus.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
    }
    if (classStatus.value.length > 0 && !filterClassId.value) {
      filterClassId.value = classStatus.value[0].class_id
    }
  } catch (e) {
    console.error('加载班级状态失败', e)
  } finally {
    loading.value = false
  }
}

function handleTeacherChange() {
  teacherSearch.value = ''
  if (isAdmin.value && filterTeacherId.value) {
    const teacher = teacherClasses.value.find(t => t.teacher_id === filterTeacherId.value)
    classStatus.value = teacher?.classes || []
    // 重置班级选择
    filterClassId.value = classStatus.value.length > 0 ? classStatus.value[0].class_id : null
    loadWorks()
  }
}

function handleTeacherSearch() {
  // 搜索时清空选择
  filterTeacherId.value = null
  classStatus.value = teacherClasses.value.flatMap(t => t.classes || [])
  filterClassId.value = classStatus.value.length > 0 ? classStatus.value[0].class_id : null
  loadWorks()
}

async function loadSemesters() {
  try {
    const res = await archiveAPI.getSemesters()
    semesters.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
  } catch (e) {
    console.error('加载学期失败', e)
  }
}

async function loadWorks() {
  loadingWorks.value = true
  try {
    const params = {}
    if (filterClassId.value) params.class_id = filterClassId.value
    const workType = currentWorkView.value
    if (workType === 'TEAM') {
      const res = await archiveAPI.getWorks({ ...params, work_type: 'TEAM' })
      teamWorks.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
      individualWorks.value = []
    } else {
      const res = await archiveAPI.getWorks({ ...params, work_type: 'INDIVIDUAL' })
      individualWorks.value = Array.isArray(res) ? res : (res?.items || res?.data || [])
      teamWorks.value = []
    }
    selectedIndividualIds.value = []
    selectedTeamIds.value = []
    cancelInlineEdit()
  } catch (e) {
    console.error('加载作品失败', e)
  } finally {
    loadingWorks.value = false
  }
}

async function refreshAll() {
  await Promise.all([loadClassStatus(), loadWorks()])
}

function _safeOtherCount(otherFilesStr) {
  try {
    const arr = JSON.parse(otherFilesStr || '[]')
    return Array.isArray(arr) ? arr.length : 0
  } catch {
    return 0
  }
}

function buildFileUrl(filePath) {
  if (!filePath) return ''
  const value = String(filePath || '')
  if (/^https?:\/\//i.test(value)) return value
  if (value.startsWith('/')) return value
  return `/api/v1/archives/file?path=${encodeURIComponent(value)}`
}

function getFileName(filePath) {
  if (!filePath) return ''
  try {
    const clean = String(filePath).split('?')[0]
    const parts = clean.split('/')
    let fileName = parts[parts.length - 1] || clean
    fileName = decodeURIComponent(fileName)
    return fileName
  } catch {
    const clean = String(filePath).split('?')[0]
    const parts = clean.split('/')
    return parts[parts.length - 1] || clean
  }
}
function safeParseJsonArray(val) {
  try {
    const arr = JSON.parse(val || '[]')
    return Array.isArray(arr) ? arr : []
  } catch {
    return []
  }
}

function getWorkAttachments(work) {
  if (!work) return []
  const sig = `${work.doc_url || ''}|${work.ppt_url || ''}|${work.video_url || ''}|${work.code_url || ''}|${work.other_files || ''}`
  if (work.__attachments && work.__attachments_sig === sig) return work.__attachments
  const files = []
  const pushOne = (kind, path, icon) => {
    if (!path) return
    const name = getFileName(path) || kind
    files.push({
      key: `${kind}:${path}`,
      kind,
      name,
      icon,
      url: buildFileUrl(path),
      rawPath: path
    })
  }

  pushOne('doc', work.doc_url, 'fas fa-file-word text-blue-600')
  pushOne('ppt', work.ppt_url, 'fas fa-file-powerpoint text-orange-600')
  pushOne('video', work.video_url, 'fas fa-video text-red-600')
  pushOne('code', work.code_url, 'fas fa-file-archive text-yellow-600')

  const others = safeParseJsonArray(work.other_files)
  others.forEach((item, idx) => {
    if (!item) return
    const path = typeof item === 'string' ? String(item || '').trim() : String(item.path || '').trim()
    if (!path) return
    const title = typeof item === 'object' && item ? String(item.title || '').trim() : ''
    const description = typeof item === 'object' && item ? String(item.description || '').trim() : ''
    const ext = getFileExt(description || path)
    let icon = 'fas fa-paperclip text-gray-600'
    if (['ppt', 'pptx'].includes(ext)) icon = 'fas fa-file-powerpoint text-orange-600'
    else if (['doc', 'docx'].includes(ext)) icon = 'fas fa-file-word text-blue-600'
    else if (['mp4', 'webm', 'ogg', 'mov', 'm4v'].includes(ext)) icon = 'fas fa-video text-red-600'
    else if (['zip', 'rar', '7z'].includes(ext)) icon = 'fas fa-file-archive text-yellow-600'
    const displayName = description || getFileName(path) || '其他附件'
    files.push({
      key: `other:${idx}:${path}:${title}`,
      kind: 'other',
      name: displayName,
      description,
      icon,
      url: buildFileUrl(path),
      rawPath: path
    })
  })

  work.__attachments = files
  work.__attachments_sig = sig
  return files
}

function getFileExt(value) {
  const clean = String(value || '').split('?')[0].toLowerCase()
  if (!clean.includes('.')) return ''
  return clean.split('.').pop() || ''
}

function isOfficeFile(value) {
  const ext = getFileExt(value)
  return ['doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx'].includes(ext)
}

function openPreviewFile(file) {
  if (!file?.url) return
  previewFile.value = { ...file }
  showPreviewDialog.value = true
}

const previewUrl = computed(() => previewFile.value?.url || '')
const previewName = computed(() => previewFile.value?.name || '')
const previewRawPath = computed(() => previewFile.value?.rawPath || '')
const previewAbsoluteUrl = computed(() => {
  const url = previewUrl.value || ''
  if (!url) return ''
  if (/^https?:\/\//i.test(url)) return url
  if (url.startsWith('/')) return `${window.location.origin}${url}`
  return `${window.location.origin}/${url}`
})
const previewLocalOfficeUrl = computed(() => {
  if (!previewRawPath.value) return ''
  return `/api/v1/archives/preview?path=${encodeURIComponent(previewRawPath.value)}`
})
const previewOfficeAvailable = computed(() => {
  const raw = previewAbsoluteUrl.value
  if (!raw) return false
  let host = ''
  try {
    host = new URL(raw).hostname
  } catch {
    return false
  }
  if (!host) return false
  const lower = host.toLowerCase()
  if (lower === 'localhost' || lower === '127.0.0.1' || lower === '0.0.0.0' || lower === '::1') return false
  if (lower.endsWith('.local')) return false
  const parts = lower.split('.')
  if (parts.length === 4 && parts.every(p => /^\d+$/.test(p))) {
    const nums = parts.map(p => Number(p))
    if (nums[0] === 10) return false
    if (nums[0] === 192 && nums[1] === 168) return false
    if (nums[0] === 172 && nums[1] >= 16 && nums[1] <= 31) return false
  }
  return true
})
const previewOfficeUrl = computed(() => {
  const raw = previewAbsoluteUrl.value
  if (!raw) return ''
  return `https://view.officeapps.live.com/op/embed.aspx?src=${encodeURIComponent(raw)}`
})
const previewKind = computed(() => {
  const name = previewName.value || previewUrl.value
  const clean = String(name || '').split('?')[0].toLowerCase()
  const ext = clean.includes('.') ? clean.split('.').pop() : ''
  if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'].includes(ext)) return 'image'
  if (ext === 'pdf') return 'pdf'
  if (['doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx'].includes(ext)) return 'office'
  if (['mp4', 'webm', 'ogg', 'mov', 'm4v'].includes(ext)) return 'video'
  return 'other'
})

function formatWorkFiles(work) {
  if (!work) return '-'
  const parts = []
  if (work.doc_url) parts.push('Word')
  if (work.ppt_url) parts.push('PPT')
  if (work.video_url) parts.push('视频')
  if (work.code_url) parts.push('代码')
  const otherCount = _safeOtherCount(work.other_files)
  if (otherCount > 0) parts.push(`其他(${otherCount})`)
  return parts.length > 0 ? parts.join(' / ') : '无'
}

function formatScoreValue(score) {
  if (score === null || score === undefined || score === '') return '-'
  const n = Number(score)
  if (Number.isNaN(n)) return String(score)
  return n % 1 === 0 ? String(n) : n.toFixed(2)
}

function getJudgeScoreItems(work) {
  if (!work) return []
  const items = []
  const judgeKeys = Object.keys(work).filter(k => /^judge\d+_name$/.test(k))
  judgeKeys
    .map(k => {
      const match = k.match(/\d+/)
      const index = match ? Number(match[0]) : 0
      return {
        index,
        name: work[k],
        score: work[`judge${index}_score`]
      }
    })
    .sort((a, b) => a.index - b.index)
    .forEach(judge => {
      const hasName = judge.name !== null && judge.name !== undefined && String(judge.name).trim() !== ''
      const hasScore = judge.score !== null && judge.score !== undefined && judge.score !== ''
      if (!hasName && !hasScore) return
      items.push({
        key: `judge-${judge.index}`,
        label: hasName ? String(judge.name) : `评委${judge.index || ''}`.trim(),
        value: formatScoreValue(judge.score)
      })
    })

  items.push({
    key: 'avg',
    label: '平均分',
    value: formatScoreValue(work.final_score),
    isAvg: true
  })

  return items
}

function openArchiveDialog(cls) {
  selectedClass.value = cls
  archiveForm.value = {
    archive_semester: '',
    work_type: null
  }
  showArchiveDialog.value = true
}

async function doArchive() {
  if (!archiveForm.value.archive_semester) return
  archiving.value = true
  try {
    await archiveAPI.batchArchive({
      class_id: selectedClass.value.class_id,
      work_type: archiveForm.value.work_type,
      archive_semester: archiveForm.value.archive_semester
    })
    showArchiveDialog.value = false
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('归档成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '归档失败', 'error')
  } finally {
    archiving.value = false
  }
}

async function downloadPackage(cls) {
  try {
    const params = { class_id: cls.class_id }
    if (cls.team_works > 0 && cls.individual_works > 0) {
      const teamOnly = await uiConfirm('请选择下载类型', { title: '下载归档材料', okText: '下载团队作业', cancelText: '下载个人作业' })
      params.work_type = teamOnly ? 'TEAM' : 'INDIVIDUAL'
    }
    const blob = await archiveAPI.downloadPackage(params)
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `归档材料_${cls.class_name}.zip`)
    document.body.appendChild(link)
    link.click()
    link.remove()
  } catch (e) {
    notify('下载失败：' + (e.response?.data?.detail || e.message), 'error')
  }
}

function handleFileChange(e) {
  const file = e.target.files[0]
  if (file) {
    importForm.value.file = file
  }
}

function handleZipChange(e) {
  const file = e.target.files[0]
  if (file) {
    importForm.value.materials_zip = file
  }
}

async function doImport() {
  if (!importForm.value.file || !importForm.value.class_id || !importForm.value.archive_semester) {
    notify('请填写完整信息', 'warning')
    return
  }
  importing.value = true
  try {
    const res = await archiveAPI.importExcel({
      file: importForm.value.file,
      materials_zip: importForm.value.materials_zip,
      class_id: importForm.value.class_id,
      archive_semester: importForm.value.archive_semester
    })
    showImportDialog.value = false
    await Promise.all([loadClassStatus(), loadWorks()])
    notify(res.message || '导入成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '导入失败', 'error')
  } finally {
    importing.value = false
  }
}

// 材料上传相关函数
async function loadClassStudentsAndTeams(classId) {
  try {
    const studentsRes = await archiveAPI.getWorks({ class_id: classId, work_type: 'INDIVIDUAL' })
    classStudents.value = []
    // 从作品中提取学生信息
    const studentSet = new Set()
    const works = Array.isArray(studentsRes) ? studentsRes : (studentsRes?.items || studentsRes?.data || [])
    works.forEach(w => {
      if (w.uploader_id && !studentSet.has(w.uploader_id)) {
        studentSet.add(w.uploader_id)
        classStudents.value.push({ id: w.uploader_id, real_name: w.uploader_name, username: w.uploader_id })
      }
    })
    
    const teamsRes = await archiveAPI.getWorks({ class_id: classId, work_type: 'TEAM' })
    classTeams.value = []
    const teamSet = new Set()
    const teamWorks = Array.isArray(teamsRes) ? teamsRes : (teamsRes?.items || teamsRes?.data || [])
    teamWorks.forEach(w => {
      if (w.team_id && !teamSet.has(w.team_id)) {
        teamSet.add(w.team_id)
        classTeams.value.push({ id: w.team_id, name: w.team_name })
      }
    })
  } catch (e) {
    console.error('加载班级数据失败', e)
  }
}

function resolveStudentNameById(id) {
  const target = classStudents.value.find(stu => stu.id === id)
  return target ? (target.real_name || target.username || '') : ''
}

function resolveTeamNameById(id) {
  const target = classTeams.value.find(team => team.id === id)
  return target ? (target.name || '') : ''
}

function getSelectedClassName() {
  if (!materialForm.value.class_id) return ''
  const target = classStatus.value.find(c => c.class_id === materialForm.value.class_id)
  return target ? target.class_name : ''
}

function resolveUserByName(name) {
  const target = classStudents.value.find(stu => (stu.real_name || stu.username) === name)
  return target || null
}

function resolveTeamByName(name) {
  const target = classTeams.value.find(team => team.name === name)
  return target || null
}

function onExcelSearch(item, value) {
  if (!item) return
  const query = String(value || '').trim()
  const listKey = '__name_suggestions'
  const timerKey = '__name_timer'
  if (!query) {
    item[listKey] = []
    return
  }
  if (item[timerKey]) {
    window.clearTimeout(item[timerKey])
  }
  item[timerKey] = window.setTimeout(async () => {
    try {
      const res = await archiveAPI.excelSearch({
        q: query,
        kind: 'person_or_team',
        limit: 10
      })
      const list = Array.isArray(res) ? res : (res?.items || res?.data || [])
      item[listKey] = list
    } catch {
      item[listKey] = []
    }
  }, 200)
}

async function doRecognizeMaterials() {
  materialImporting.value = true
  try {
    if (materialForm.value.class_id) {
      await loadClassStudentsAndTeams(materialForm.value.class_id)
    }

    const res = await archiveAPI.recognizeMaterials({
      class_id: materialForm.value.class_id,
      archive_semester: materialForm.value.archive_semester,
      ppt_zip: materialForm.value.ppt_zip,
      doc_zip: materialForm.value.doc_zip,
      other_zip: materialForm.value.other_zip
    })
    recognizeResults.value = res
    // 初始化未能识别的材料列表
    editingMaterials.value = res.unrecognized.map(item => ({
      ...item,
      __name_value: item.user_name || item.team_name || '',
      __name_suggestions: [],
      __name_timer: null
    }))
    showImportDialog.value = false
    showRecognizeResultDialog.value = true
  } catch (e) {
    notify(e.response?.data?.detail || '识别失败', 'error')
  } finally {
    materialImporting.value = false
  }
}

async function doConfirmMaterials() {
  // 合并成功和编辑后的未能识别材料
  const allMaterials = [
    ...recognizeResults.value.success,
    ...editingMaterials.value
  ]
  
  if (allMaterials.length === 0) {
    notify('没有可保存的材料', 'warning')
    return
  }

  if (!materialForm.value.class_id || !materialForm.value.archive_semester) {
    notify('请选择班级与归档学期', 'warning')
    return
  }

  const resolvedMaterials = allMaterials.map(item => {
    if (item.recognized_type && item.recognized_type !== 'UNRECOGNIZED') {
      return item
    }

    const nameInput = String(item.__name_value || '').trim()
    if (!nameInput) {
      return { ...item, __invalid: '姓名/团队不能为空' }
    }

    const team = resolveTeamByName(nameInput)
    if (team) {
      return {
        ...item,
        recognized_type: 'TEAM',
        team_id: team.id,
        team_name: team.name
      }
    }

    const user = resolveUserByName(nameInput)
    if (user) {
      return {
        ...item,
        recognized_type: 'INDIVIDUAL',
        user_id: user.id,
        user_name: user.real_name || user.username
      }
    }

    return { ...item, __invalid: '未匹配到学生或团队' }
  })

  const invalidItem = resolvedMaterials.find(item => item.__invalid)
  if (invalidItem) {
    notify(invalidItem.__invalid, 'warning')
    return
  }
  
  // 计算需要上传的文件总数
  const totalFiles = resolvedMaterials.length + 
    (materialForm.value.ppt_zip ? 1 : 0) + 
    (materialForm.value.doc_zip ? 1 : 0) + 
    (materialForm.value.other_zip ? 1 : 0)
  
  materialImporting.value = true
  showUploadProgress.value = true
  uploadProgress.value = { current: 0, total: totalFiles }
  
  // 上传进度回调
  const handleUploadProgress = (progressEvent) => {
    if (progressEvent.total > 0) {
      const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total)
      // 根据上传百分比估算已处理的文件数
      uploadProgress.value.current = Math.round((percentCompleted / 100) * totalFiles)
    }
  }
  
  try {
    const res = await archiveAPI.confirmMaterials({
      class_id: materialForm.value.class_id,
      archive_semester: materialForm.value.archive_semester,
      materials: resolvedMaterials,
      ppt_zip: materialForm.value.ppt_zip,
      doc_zip: materialForm.value.doc_zip,
      other_zip: materialForm.value.other_zip
    }, handleUploadProgress)
    
    uploadProgress.value.current = totalFiles
    
    setTimeout(() => {
      showRecognizeResultDialog.value = false
      showUploadProgress.value = false
      uploadProgress.value = { current: 0, total: 0 }
    }, 500)
    
    // 重置表单
    materialForm.value = {
      class_id: null,
      archive_semester: '',
      ppt_zip: null,
      doc_zip: null,
      other_zip: null
    }
    await Promise.all([loadClassStatus(), loadWorks()])
    notify(res.message || '保存成功', 'success')
  } catch (e) {
    showUploadProgress.value = false
    uploadProgress.value = { current: 0, total: 0 }
    notify(e.response?.data?.detail || '保存失败', 'error')
  } finally {
    materialImporting.value = false
  }
}

async function openManageDialog(workId) {
  showManageDialog.value = true
  manageMode.value = 'edit'
  selectedWork.value = null
  manageUploads.value = { doc_file: null, ppt_file: null, video_file: null, code_file: null, other_files: [] }
  try {
    const res = await archiveAPI.getWork(workId)
    selectedWork.value = res
    editWorkForm.value = {
      title: res.title || '',
      work_type: res.work_type || 'INDIVIDUAL',
      is_archived: !!res.is_archived,
      archive_semester: res.archive_semester || '',
      description: res.description || ''
    }
  } catch (e) {
    showManageDialog.value = false
    notify(e.response?.data?.detail || '加载失败', 'error')
  }
}

function openCreateDialog() {
  if (!filterClassId.value) {
    notify('请先选择具体班级', 'warning')
    return
  }
  manageMode.value = 'create'
  showManageDialog.value = true
  selectedWork.value = { id: null, doc_url: null, ppt_url: null, video_url: null, code_url: null, other_files: null }
  manageUploads.value = { doc_file: null, ppt_file: null, video_file: null, code_file: null, other_files: [] }
  editWorkForm.value = {
    title: '',
    work_type: currentWorkView.value,
    is_archived: true,
    archive_semester: '',
    description: ''
  }
}

function switchWorkView(view) {
  if (view !== 'INDIVIDUAL' && view !== 'TEAM') return
  currentWorkView.value = view
}

function closeManageDialog() {
  showManageDialog.value = false
  manageMode.value = 'edit'
  selectedWork.value = null
}

async function saveWork() {
  const wasCreate = manageMode.value === 'create'
  savingWork.value = true
  try {
    if (manageMode.value === 'create') {
      const created = await archiveAPI.createWork({
        class_id: filterClassId.value,
        title: editWorkForm.value.title,
        work_type: editWorkForm.value.work_type,
        is_archived: editWorkForm.value.is_archived,
        archive_semester: editWorkForm.value.archive_semester,
        description: editWorkForm.value.description
      })
      selectedWork.value = created
      manageMode.value = 'edit'
    } else {
      const res = await archiveAPI.updateWork(selectedWork.value.id, {
        title: editWorkForm.value.title,
        work_type: editWorkForm.value.work_type,
        is_archived: editWorkForm.value.is_archived,
        archive_semester: editWorkForm.value.archive_semester,
        description: editWorkForm.value.description
      })
      selectedWork.value = res
    }
    await Promise.all([loadClassStatus(), loadWorks()])
    notify(wasCreate ? '创建成功' : '保存成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '保存失败', 'error')
  } finally {
    savingWork.value = false
  }
}

async function clearField(field) {
  if (!selectedWork.value) return
  savingWork.value = true
  try {
    const payload = {}
    payload[field] = ''
    const res = await archiveAPI.updateWork(selectedWork.value.id, payload)
    selectedWork.value = res
    await loadWorks()
  } catch (e) {
    notify(e.response?.data?.detail || '操作失败', 'error')
  } finally {
    savingWork.value = false
  }
}

async function clearOtherFiles() {
  if (!selectedWork.value) return
  savingWork.value = true
  try {
    const res = await archiveAPI.updateWork(selectedWork.value.id, { other_files: [] })
    selectedWork.value = res
    await loadWorks()
  } catch (e) {
    notify(e.response?.data?.detail || '操作失败', 'error')
  } finally {
    savingWork.value = false
  }
}

function onManageFileChange(e, key) {
  const files = e.target.files
  if (!files || files.length === 0) return
  if (key === 'other_files') {
    manageUploads.value.other_files = Array.from(files)
    return
  }
  manageUploads.value[key] = files[0]
}

async function uploadMaterials() {
  if (!selectedWork.value || !hasManageUploads.value) return
  savingWork.value = true
  try {
    const res = await archiveAPI.uploadWorkMaterials(selectedWork.value.id, manageUploads.value)
    selectedWork.value = res
    manageUploads.value = { doc_file: null, ppt_file: null, video_file: null, code_file: null, other_files: [] }
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('上传成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '上传失败', 'error')
  } finally {
    savingWork.value = false
  }
}

async function deleteSelectedWork() {
  if (!selectedWork.value) return
  const ok = await uiConfirm('确定删除该作品记录吗？', { title: '确认删除', okText: '删除', cancelText: '取消' })
  if (!ok) return
  savingWork.value = true
  try {
    await archiveAPI.deleteWork(selectedWork.value.id)
    closeManageDialog()
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('删除成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '删除失败', 'error')
  } finally {
    savingWork.value = false
  }
}

async function quickDelete(workId) {
  const ok = await uiConfirm('确定删除该作品记录吗？', { title: '确认删除', okText: '删除', cancelText: '取消' })
  if (!ok) return
  try {
    await archiveAPI.deleteWork(workId)
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('删除成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '删除失败', 'error')
  }
}

function toggleSelectAll(type, checked) {
  if (type === 'TEAM') {
    const idsOnPage = (pagedTeamWorks.value || []).map(w => w.id)
    if (!checked) {
      selectedTeamIds.value = selectedTeamIds.value.filter(id => !idsOnPage.includes(id))
    } else {
      selectedTeamIds.value = Array.from(new Set([...selectedTeamIds.value, ...idsOnPage]))
    }
  } else {
    const idsOnPage = (pagedIndividualWorks.value || []).map(w => w.id)
    if (!checked) {
      selectedIndividualIds.value = selectedIndividualIds.value.filter(id => !idsOnPage.includes(id))
    } else {
      selectedIndividualIds.value = Array.from(new Set([...selectedIndividualIds.value, ...idsOnPage]))
    }
  }
}

function _getSelectedIds(type) {
  return type === 'TEAM' ? selectedTeamIds.value : selectedIndividualIds.value
}

async function batchSetArchived(type, archived) {
  const ids = _getSelectedIds(type)
  if (!ids || ids.length === 0) {
    notify('请先勾选要操作的作品', 'warning')
    return
  }
  try {
    await archiveAPI.batchUpdateWorks({ ids, is_archived: archived })
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('批量操作成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '批量操作失败', 'error')
  }
}

async function batchSetSemester(type) {
  const ids = _getSelectedIds(type)
  if (!ids || ids.length === 0) {
    notify('请先勾选要操作的作品', 'warning')
    return
  }
  batchSemesterType.value = type
  batchSemesterValue.value = ''
  showBatchSemesterDialog.value = true
}

async function batchDelete(type) {
  const ids = _getSelectedIds(type)
  if (!ids || ids.length === 0) {
    notify('请先勾选要删除的作品', 'warning')
    return
  }
  const ok = await uiConfirm(`确定删除选中的 ${ids.length} 条作品记录吗？`, { title: '确认删除', okText: '删除', cancelText: '取消' })
  if (!ok) return
  try {
    await archiveAPI.batchDeleteWorks({ ids })
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('批量删除成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '批量删除失败', 'error')
  }
}

function closeBatchSemesterDialog() {
  showBatchSemesterDialog.value = false
  batchSemesterValue.value = ''
}

async function applyBatchSemester() {
  const type = batchSemesterType.value
  const ids = _getSelectedIds(type)
  if (!ids || ids.length === 0) {
    notify('请先勾选要操作的作品', 'warning')
    return
  }
  const value = batchSemesterValue.value === '__CLEAR__' ? '' : batchSemesterValue.value
  applyingBatchSemester.value = true
  try {
    await archiveAPI.batchUpdateWorks({ ids, archive_semester: value })
    closeBatchSemesterDialog()
    await Promise.all([loadClassStatus(), loadWorks()])
    notify('批量操作成功', 'success')
  } catch (e) {
    notify(e.response?.data?.detail || '批量操作失败', 'error')
  } finally {
    applyingBatchSemester.value = false
  }
}
</script>
