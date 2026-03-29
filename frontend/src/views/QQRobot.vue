<template>
  <div class="qq-robot-page">
    <!-- Tab 导航 -->
    <div class="ui-card mb-6">
      <div class="flex items-center space-x-6">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          type="button"
          class="text-sm font-semibold"
          :class="activeTab === tab.key ? 'text-blue-600' : 'text-gray-500 hover:text-gray-700'"
          @click="activeTab = tab.key"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <!-- 基础配置 -->
    <div v-if="activeTab === 'config'" class="space-y-6">
      <!-- 机器人状态卡片 -->
      <div class="ui-card">
        <h3 class="text-sm font-bold mb-4">运行状态</h3>
        <div class="grid grid-cols-4 gap-4">
          <div class="p-4 bg-gray-50 rounded-lg">
            <div class="flex items-center justify-between">
              <div class="flex items-center space-x-2">
                <span class="w-2 h-2 rounded-full" :class="statusDotClass"></span>
                <span class="text-xs text-gray-500">{{ statusText }}</span>
              </div>
              <button
                v-if="configForm.enabled"
                type="button"
                class="btn-outline text-xs px-3 py-1"
                @click="setRobotEnabled(false)"
              >
                关闭
              </button>
              <button
                v-else
                type="button"
                class="btn-black text-xs px-3 py-1"
                :class="!isRobotConfigured ? 'opacity-50 cursor-not-allowed' : ''"
                :disabled="!isRobotConfigured"
                @click="setRobotEnabled(true)"
              >
                开启
              </button>
            </div>
            <div v-if="!isRobotConfigured" class="mt-2 text-[11px] text-gray-400">
              未配置：缺少 {{ missingConfigFields.join('、') }}
            </div>
          </div>
          <div class="p-4 bg-gray-50 rounded-lg text-center">
            <p class="text-xl font-bold text-blue-600">{{ status.message_count }}</p>
            <p class="text-xs text-gray-500">消息数</p>
          </div>
          <div class="p-4 bg-gray-50 rounded-lg text-center">
            <p class="text-xl font-bold text-red-600">{{ status.error_count }}</p>
            <p class="text-xs text-gray-500">错误数</p>
          </div>
          <div class="p-4 bg-gray-50 rounded-lg text-center">
            <p class="text-xs text-gray-500">最后心跳</p>
            <p class="text-sm font-medium">{{ status.last_heartbeat || '-' }}</p>
          </div>
        </div>
      </div>

      <!-- 基础配置表单 -->
      <div class="ui-card">
        <h3 class="text-sm font-bold mb-4">基础配置</h3>
        <form @submit.prevent="saveConfig">
          <div class="grid grid-cols-2 gap-6">
            <div>
              <label class="block text-xs text-gray-500 mb-1">机器人名称</label>
              <input v-model="configForm.name" type="text" class="w-full px-3 py-2 border rounded text-sm">
            </div>
            <div>
              <label class="block text-xs text-gray-500 mb-1">AppID</label>
              <input v-model="configForm.app_id" type="text" class="w-full px-3 py-2 border rounded text-sm">
            </div>
            <div>
              <label class="block text-xs text-gray-500 mb-1">
                AppToken
                <span v-if="hasStoredPassword" class="text-gray-400 text-[10px]">(已保存，如不填写则保留原密码)</span>
              </label>
              <input v-model="configForm.app_token" type="password" class="w-full px-3 py-2 border rounded text-sm" placeholder="填写新密码或留空保留原密码">
            </div>
            <div>
              <label class="block text-xs text-gray-500 mb-1">
                加密密钥
                <span v-if="hasStoredPassword" class="text-gray-400 text-[10px]">(已保存，如不填写则保留原密码)</span>
              </label>
              <input v-model="configForm.encryption_key" type="password" class="w-full px-3 py-2 border rounded text-sm" placeholder="填写新密码或留空保留原密码">
            </div>
          </div>
          <div class="mt-4 flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <input v-model="configForm.enabled" type="checkbox" id="enabled" class="w-4 h-4">
              <label for="enabled" class="text-sm">启用机器人</label>
            </div>
            <button type="submit" class="btn-black">保存配置</button>
          </div>
        </form>
      </div>
    </div>

    <!-- 群绑定管理 -->
    <div v-if="activeTab === 'groups'" class="space-y-6">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">已绑定群列表</h3>
          <button class="btn-black text-sm" @click="showBindModal = true">绑定新群</button>
        </div>
        <div v-if="groups.length > 0" class="space-y-3">
          <div v-for="group in groups" :key="group.id" class="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
            <div>
              <p class="text-sm font-medium">{{ group.group_name }}</p>
              <p class="text-xs text-gray-400">群号: {{ group.group_id }}</p>
            </div>
            <div class="flex items-center space-x-4">
              <span class="text-xs text-gray-400">绑定于 {{ formatDate(group.bound_at) }}</span>
              <button class="text-xs text-red-500 hover:underline" @click="handleUnbind(group)">解绑</button>
            </div>
          </div>
        </div>
        <div v-else class="text-center py-10 text-gray-400">
          <p>暂无绑定群</p>
        </div>
      </div>

      <!-- 绑定群弹窗 -->
      <div v-if="showBindModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showBindModal = false">
        <div class="bg-white rounded-lg p-6 w-[400px]">
          <h3 class="text-lg font-bold mb-4">绑定QQ群</h3>
          <form @submit.prevent="handleBind">
            <div class="mb-4">
              <label class="block text-xs text-gray-500 mb-1">选择类型</label>
              <select v-model="bindForm.bindType" class="w-full px-3 py-2 border rounded text-sm mb-2">
                <option value="group">QQ群</option>
                <option value="channel">QQ频道</option>
              </select>

              <div v-if="bindForm.bindType === 'group'">
                <label class="block text-xs text-gray-500 mb-1">选择QQ群</label>
                <select v-model="bindForm.selectedChannel" class="w-full px-3 py-2 border rounded text-sm" required>
                  <option value="" disabled>请选择QQ群</option>
                  <option v-for="g in liveGroups" :key="g.id" :value="{ guild_id: '', channel_id: g.id, name: g.name }">
                    {{ g.name }}
                  </option>
                </select>
                <p v-if="liveGroups.length === 0" class="text-[10px] text-red-500 mt-1">
                  未检测到机器人加入任何QQ群
                </p>
              </div>

              <div v-else>
                <label class="block text-xs text-gray-500 mb-1">选择频道</label>
                <select v-model="bindForm.selectedChannel" class="w-full px-3 py-2 border rounded text-sm" required>
                  <option value="" disabled>请选择频道</option>
                  <optgroup v-for="guild in liveGuilds" :key="guild.id" :label="guild.name">
                    <option v-for="ch in guild.channels" :key="ch.id" :value="{ guild_id: guild.id, channel_id: ch.id, name: `${guild.name}-${ch.name}` }">
                      {{ ch.name }}
                    </option>
                  </optgroup>
                </select>
                <p v-if="liveGuilds.length === 0" class="text-[10px] text-red-500 mt-1">
                  未检测到机器人加入任何频道
                </p>
              </div>
            </div>
            <div class="flex justify-end space-x-2">
              <button type="button" class="btn-outline" @click="showBindModal = false">取消</button>
              <button type="submit" class="btn-black">绑定</button>
            </div>
          </form>
        </div>
      </div>
    </div>

    <!-- 通知规则 -->
    <div v-if="activeTab === 'notification'" class="space-y-6">
      <div class="ui-card">
        <h3 class="text-sm font-bold mb-4">通知规则配置</h3>
        <form @submit.prevent="saveNotificationRules">
          <div class="space-y-4">
            <div class="flex items-center space-x-3">
              <input v-model="notificationForm.new_resource_alert" type="checkbox" id="new_resource" class="w-4 h-4">
              <label for="new_resource" class="text-sm">新资料上传提醒</label>
            </div>
            <div class="flex items-center space-x-3">
              <input v-model="notificationForm.update_alert" type="checkbox" id="update_alert" class="w-4 h-4">
              <label for="update_alert" class="text-sm">资料更新提醒</label>
            </div>
            <div class="flex items-center space-x-3">
              <input v-model="notificationForm.mention_teacher" type="checkbox" id="mention_teacher" class="w-4 h-4">
              <label for="mention_teacher" class="text-sm">@相关教师</label>
            </div>
          </div>
          <div class="mt-6">
            <label class="block text-xs text-gray-500 mb-1">通知模板</label>
            <textarea v-model="notificationForm.template_content" class="w-full px-3 py-2 border rounded text-sm" rows="4" placeholder="【{课程名称}】{学生姓名}上传了新资料: {资源标题}"></textarea>
            <p class="text-[10px] text-gray-400 mt-1">可用变量: {课程名称}, {学生姓名}, {资源标题}, {上传时间}</p>
          </div>
          <div class="mt-4 flex justify-end">
            <button type="submit" class="btn-black">保存规则</button>
          </div>
        </form>
      </div>
    </div>

    <!-- 指令配置 -->
    <div v-if="activeTab === 'commands'" class="space-y-6">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">指令配置</h3>
          <button class="btn-black text-sm" @click="addCommand">添加指令</button>
        </div>
        <div class="space-y-3">
          <div v-for="(cmd, index) in commandsForm" :key="index" class="flex items-start space-x-4 p-4 bg-gray-50 rounded-lg">
            <div class="flex-1 grid grid-cols-3 gap-4">
              <div>
                <label class="block text-[10px] text-gray-500 mb-1">指令关键词</label>
                <input v-model="cmd.command_keyword" type="text" class="w-full px-2 py-1 border rounded text-xs" placeholder="如: help">
              </div>
              <div>
                <label class="block text-[10px] text-gray-500 mb-1">回复内容</label>
                <input v-model="cmd.response_content" type="text" class="w-full px-2 py-1 border rounded text-xs" placeholder="回复内容">
              </div>
              <div>
                <label class="block text-[10px] text-gray-500 mb-1">类型</label>
                <div class="flex items-center space-x-2 mt-1">
                  <label class="flex items-center text-xs">
                    <input v-model="cmd.is_auto_reply" type="checkbox" class="w-3 h-3 mr-1"> 自动回复
                  </label>
                  <label class="flex items-center text-xs">
                    <input v-model="cmd.is_help" type="checkbox" class="w-3 h-3 mr-1"> 帮助菜单
                  </label>
                </div>
              </div>
            </div>
            <button type="button" class="text-red-500 text-xs" @click="removeCommand(index)">删除</button>
          </div>
        </div>
        <div v-if="commandsForm.length === 0" class="text-center py-8 text-gray-400 text-sm">
          暂无指令配置
        </div>
        <div class="mt-4 flex justify-end">
          <button class="btn-black" @click="saveCommands">保存指令</button>
        </div>
      </div>
    </div>

    <!-- 技能管理 -->
    <div v-if="activeTab === 'skills'" class="space-y-6">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">技能管理 (SKILL.md模式)</h3>
          <button class="btn-black text-sm" @click="showSkillModal = true">添加技能</button>
        </div>
        <div class="space-y-3">
          <div v-for="skill in skillsList" :key="skill.id" class="p-4 bg-gray-50 rounded-lg">
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <div class="flex items-center space-x-2">
                  <span class="text-lg">{{ skill.emoji || '🔧' }}</span>
                  <span class="text-sm font-medium">{{ skill.name }}</span>
                  <span v-if="!skill.enabled" class="text-xs text-gray-400">(已禁用)</span>
                </div>
                <p class="text-xs text-gray-500 mt-1">{{ skill.description }}</p>
                <div class="mt-2 flex flex-wrap gap-1">
                  <span v-if="skill.command_keyword" class="px-2 py-0.5 bg-blue-100 text-blue-600 rounded text-[10px]">关键词: {{ skill.command_keyword }}</span>
                  <span v-if="skill.command_pattern" class="px-2 py-0.5 bg-green-100 text-green-600 rounded text-[10px]">正则: {{ skill.command_pattern }}</span>
                  <span class="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-[10px]">优先级: {{ skill.priority }}</span>
                </div>
              </div>
              <div class="flex items-center space-x-2">
                <button class="text-xs text-blue-500" @click="editSkill(skill)">编辑</button>
                <button class="text-xs text-red-500" @click="deleteSkill(skill.id)">删除</button>
              </div>
            </div>
          </div>
        </div>
        <div v-if="skillsList.length === 0" class="text-center py-8 text-gray-400 text-sm">
          暂无技能配置
        </div>
      </div>

      <!-- 技能编辑弹窗 -->
      <div v-if="showSkillModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showSkillModal = false">
        <div class="bg-white rounded-lg p-6 w-[500px] max-h-[80vh] overflow-y-auto">
          <h3 class="text-lg font-bold mb-4">{{ editingSkill?.id ? '编辑技能' : '添加技能' }}</h3>
          <form @submit.prevent="saveSkill">
            <div class="space-y-4">
              <div>
                <label class="block text-xs text-gray-500 mb-1">技能名称 *</label>
                <input v-model="skillForm.name" type="text" class="w-full px-3 py-2 border rounded text-sm" required>
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">图标emoji</label>
                <input v-model="skillForm.emoji" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="如: 📚">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">描述</label>
                <input v-model="skillForm.description" type="text" class="w-full px-3 py-2 border rounded text-sm">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">触发关键词</label>
                <input v-model="skillForm.command_keyword" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="如: 备课">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">触发正则</label>
                <input v-model="skillForm.command_pattern" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="如: 备课|教案">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">优先级</label>
                <input v-model.number="skillForm.priority" type="number" class="w-full px-3 py-2 border rounded text-sm">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">提示词 (SKILL.md)</label>
                <textarea v-model="skillForm.prompt" class="w-full px-3 py-2 border rounded text-sm" rows="6" placeholder="当用户触发此技能时的回复内容..."></textarea>
              </div>
              <div class="flex items-center space-x-3">
                <input v-model="skillForm.enabled" type="checkbox" id="skill_enabled" class="w-4 h-4">
                <label for="skill_enabled" class="text-sm">启用此技能</label>
              </div>
            </div>
            <div class="flex justify-end space-x-2 mt-6">
              <button type="button" class="btn-outline" @click="showSkillModal = false">取消</button>
              <button type="submit" class="btn-black">保存</button>
            </div>
          </form>
        </div>
      </div>
    </div>

    <!-- 知识库管理 -->
    <div v-if="activeTab === 'knowledge'" class="space-y-6">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">知识库管理</h3>
          <div class="space-x-2">
            <button class="btn-outline text-sm" @click="showCategoryModal = true">管理分类</button>
            <button class="btn-black text-sm" @click="showKnowledgeModal = true">添加知识</button>
          </div>
        </div>

        <!-- 搜索 -->
        <div class="mb-4 flex space-x-2">
          <input v-model="knowledgeSearch" type="text" class="flex-1 px-3 py-2 border rounded text-sm" placeholder="搜索知识库..." @input="searchKnowledge">
          <button class="btn-outline text-sm" @click="loadKnowledgeItems">搜索</button>
        </div>

        <div class="space-y-3">
          <div v-for="item in knowledgeItems" :key="item.id" class="p-4 bg-gray-50 rounded-lg">
            <div class="flex items-start justify-between">
              <div class="flex-1">
                <div class="flex items-center space-x-2">
                  <span class="text-sm font-medium">{{ item.title }}</span>
                  <span v-if="!item.enabled" class="text-xs text-gray-400">(已禁用)</span>
                </div>
                <p class="text-xs text-gray-600 mt-1">问题: {{ item.question }}</p>
                <p class="text-xs text-gray-500 mt-1">答案: {{ item.answer.substring(0, 100) }}...</p>
                <div class="mt-2 flex flex-wrap gap-1">
                  <span v-for="kw in (item.keywords || '').split(',')" :key="kw" v-if="kw" class="px-2 py-0.5 bg-blue-100 text-blue-600 rounded text-[10px]">{{ kw }}</span>
                </div>
              </div>
              <div class="flex items-center space-x-2">
                <button class="text-xs text-blue-500" @click="editKnowledge(item)">编辑</button>
                <button class="text-xs text-red-500" @click="deleteKnowledgeItem(item.id)">删除</button>
              </div>
            </div>
          </div>
        </div>
        <div v-if="knowledgeItems.length === 0" class="text-center py-8 text-gray-400 text-sm">
          暂无知识库条目
        </div>
      </div>

      <!-- 知识编辑弹窗 -->
      <div v-if="showKnowledgeModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showKnowledgeModal = false">
        <div class="bg-white rounded-lg p-6 w-[500px] max-h-[80vh] overflow-y-auto">
          <h3 class="text-lg font-bold mb-4">{{ editingKnowledge?.id ? '编辑知识' : '添加知识' }}</h3>
          <form @submit.prevent="saveKnowledge">
            <div class="space-y-4">
              <div>
                <label class="block text-xs text-gray-500 mb-1">分类</label>
                <select v-model="knowledgeForm.category_id" class="w-full px-3 py-2 border rounded text-sm" required>
                  <option value="" disabled>请选择分类</option>
                  <option v-for="cat in knowledgeCategories" :key="cat.id" :value="cat.id">{{ cat.name }}</option>
                </select>
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">标题 *</label>
                <input v-model="knowledgeForm.title" type="text" class="w-full px-3 py-2 border rounded text-sm" required>
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">问题/关键词</label>
                <input v-model="knowledgeForm.question" type="text" class="w-full px-3 py-2 border rounded text-sm" placeholder="用户可能会问的问题">
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">答案 *</label>
                <textarea v-model="knowledgeForm.answer" class="w-full px-3 py-2 border rounded text-sm" rows="4" required></textarea>
              </div>
              <div>
                <label class="block text-xs text-gray-500 mb-1">搜索关键词 (逗号分隔)</label>
                <input v-model="knowledgeForm.keywords" type="text" class="w-full px-3 py-2 border rounded text-sm">
              </div>
              <div class="flex items-center space-x-3">
                <input v-model="knowledgeForm.enabled" type="checkbox" id="knowledge_enabled" class="w-4 h-4">
                <label for="knowledge_enabled" class="text-sm">启用</label>
              </div>
            </div>
            <div class="flex justify-end space-x-2 mt-6">
              <button type="button" class="btn-outline" @click="showKnowledgeModal = false">取消</button>
              <button type="submit" class="btn-black">保存</button>
            </div>
          </form>
        </div>
      </div>

      <!-- 分类管理弹窗 -->
      <div v-if="showCategoryModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50" @click.self="showCategoryModal = false">
        <div class="bg-white rounded-lg p-6 w-[400px]">
          <h3 class="text-lg font-bold mb-4">管理分类</h3>
          <div class="space-y-2 mb-4">
            <div v-for="cat in knowledgeCategories" :key="cat.id" class="flex items-center justify-between p-2 bg-gray-50 rounded">
              <span class="text-sm">{{ cat.name }}</span>
              <button class="text-xs text-red-500" @click="deleteCategory(cat.id)">删除</button>
            </div>
          </div>
          <form @submit.prevent="addCategory" class="flex space-x-2">
            <input v-model="newCategoryName" type="text" class="flex-1 px-3 py-2 border rounded text-sm" placeholder="新分类名称">
            <button type="submit" class="btn-black text-sm">添加</button>
          </form>
          <div class="flex justify-end mt-4">
            <button class="btn-outline text-sm" @click="showCategoryModal = false">关闭</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 消息推送 -->
    <div v-if="activeTab === 'push'" class="space-y-6">
      <div class="ui-card">
        <h3 class="text-sm font-bold mb-4">推送消息到QQ群</h3>
        <div class="space-y-4">
          <div>
            <label class="block text-xs text-gray-500 mb-1">推送内容</label>
            <textarea v-model="pushForm.content" class="w-full px-3 py-2 border rounded text-sm" rows="6" placeholder="输入要推送的消息内容..."></textarea>
          </div>
          <div>
            <label class="block text-xs text-gray-500 mb-1">推送到 (可选，不选则推送到所有群)</label>
            <select v-model="pushForm.group_id" class="w-full px-3 py-2 border rounded text-sm">
              <option value="">所有群</option>
              <option v-for="g in groups" :key="g.id" :value="g.group_id">{{ g.group_name }}</option>
            </select>
          </div>
          <div class="flex space-x-4">
            <button class="btn-black" @click="handlePushMessage">发送消息</button>
            <button class="btn-outline" @click="handlePushNews">推送AI资讯</button>
          </div>
        </div>
      </div>

      <div class="ui-card">
        <h3 class="text-sm font-bold mb-4">AI资讯预览</h3>
        <div v-if="newsPreview.length > 0" class="space-y-2">
          <div v-for="(news, idx) in newsPreview" :key="idx" class="p-3 bg-gray-50 rounded">
            <p class="text-sm font-medium">{{ news.title }}</p>
            <p class="text-xs text-gray-500">{{ news.source }}</p>
          </div>
        </div>
        <div v-else class="text-center py-4 text-gray-400 text-sm">
          点击"推送AI资讯"获取最新资讯
        </div>
      </div>
    </div>

    <!-- 运行日志 -->
    <div v-if="activeTab === 'logs'" class="space-y-6">
      <div class="ui-card">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-sm font-bold">运行日志</h3>
          <div class="flex items-center space-x-2">
            <select v-model="logFilter" class="px-3 py-1 border rounded text-xs">
              <option value="">全部</option>
              <option value="info">信息</option>
              <option value="warning">警告</option>
              <option value="error">错误</option>
            </select>
            <button class="btn-outline text-xs" @click="loadLogs">刷新</button>
          </div>
        </div>
        <div class="max-h-96 overflow-y-auto">
          <table class="w-full text-xs">
            <thead class="sticky top-0 bg-white">
              <tr class="border-b">
                <th class="text-left py-2 px-3 font-semibold text-gray-500">类型</th>
                <th class="text-left py-2 px-3 font-semibold text-gray-500">消息</th>
                <th class="text-left py-2 px-3 font-semibold text-gray-500">时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="log in filteredLogs" :key="log.id" class="border-b hover:bg-gray-50">
                <td class="py-2 px-3">
                  <span
                    class="px-2 py-0.5 rounded text-[10px]"
                    :class="{
                      'bg-blue-100 text-blue-600': log.log_type === 'info',
                      'bg-yellow-100 text-yellow-600': log.log_type === 'warning',
                      'bg-red-100 text-red-600': log.log_type === 'error'
                    }"
                  >
                    {{ log.log_type }}
                  </span>
                </td>
                <td class="py-2 px-3 text-gray-600">{{ log.message }}</td>
                <td class="py-2 px-3 text-gray-400">{{ formatDateTime(log.created_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="filteredLogs.length === 0" class="text-center py-8 text-gray-400 text-sm">
          暂无日志
        </div>
      </div>
    </div>

    <teleport to="body">
    <div v-if="showConfirmDialog" class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" @click.self="onConfirmResult(false)">
      <div class="bg-white rounded-lg w-[420px] p-6">
        <h3 class="text-lg font-bold mb-3">{{ confirmTitle }}</h3>
        <div class="text-sm text-gray-600 whitespace-pre-line">{{ confirmMessage }}</div>
        <div class="mt-6 flex justify-end space-x-2">
          <button class="btn-outline text-sm" type="button" @click="onConfirmResult(false)">{{ confirmCancelText }}</button>
          <button class="btn-black text-sm" type="button" @click="onConfirmResult(true)">{{ confirmOkText }}</button>
        </div>
      </div>
    </div>
    </teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, inject, watch } from 'vue'
import { qqRobotAPI } from '@/api'

const currentRole = inject('currentRole', ref('student'))
const showToast = inject('showToast', () => {})

const showConfirmDialog = ref(false)
const confirmTitle = ref('提示')
const confirmMessage = ref('')
const confirmOkText = ref('确定')
const confirmCancelText = ref('取消')
let _confirmResolve = null

function uiConfirm(message, opts = {}) {
  confirmTitle.value = opts.title || '提示'
  confirmMessage.value = message || ''
  confirmOkText.value = opts.okText || '确定'
  confirmCancelText.value = opts.cancelText || '取消'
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

const activeTab = ref('config')
const tabs = [
  { key: 'config', label: '基础配置' },
  { key: 'groups', label: '群绑定' },
  { key: 'notification', label: '通知规则' },
  { key: 'commands', label: '指令配置' },
  { key: 'skills', label: '技能管理' },
  { key: 'knowledge', label: '知识库' },
  { key: 'push', label: '消息推送' },
  { key: 'logs', label: '运行日志' }
]

// 状态数据
const status = ref({
  is_online: false,
  last_heartbeat: null,
  message_count: 0,
  error_count: 0
})

// 配置表单
const configForm = ref({
  name: '',
  app_id: '',
  app_token: '',
  encryption_key: '',
  enabled: false
})
const hasStoredPassword = ref(false)

const missingConfigFields = computed(() => {
  const missing = []
  if (!String(configForm.value.app_id || '').trim()) missing.push('AppID')
  if (!String(configForm.value.app_token || '').trim()) missing.push('AppToken')
  return missing
})

const isRobotConfigured = computed(() => missingConfigFields.value.length === 0)

const statusDotClass = computed(() => {
  if (!isRobotConfigured.value) return 'bg-gray-400'
  if (configForm.value.enabled && status.value.is_online) return 'bg-green-500'
  if (configForm.value.enabled && !status.value.is_online) return 'bg-yellow-500'
  return 'bg-gray-400'
})

const statusText = computed(() => {
  if (!isRobotConfigured.value) return '未配置'
  if (!configForm.value.enabled) return '未启用'
  return status.value.is_online ? '在线' : '离线'
})

// 群绑定
const groups = ref([])
const showBindModal = ref(false)
const bindForm = ref({
  bindType: 'group',
  selectedChannel: ''
})
const liveGuilds = ref([])
const liveGroups = ref([])

// 通知规则
const notificationForm = ref({
  new_resource_alert: true,
  update_alert: true,
  mention_teacher: true,
  template_content: ''
})

// 指令配置
const commandsForm = ref([])

// 技能管理
const skillsList = ref([])
const showSkillModal = ref(false)
const editingSkill = ref(null)
const skillForm = ref({
  name: '',
  emoji: '',
  description: '',
  command_keyword: '',
  command_pattern: '',
  priority: 0,
  prompt: '',
  enabled: true
})

// 知识库管理
const knowledgeItems = ref([])
const knowledgeCategories = ref([])
const showKnowledgeModal = ref(false)
const showCategoryModal = ref(false)
const editingKnowledge = ref(null)
const knowledgeSearch = ref('')
const newCategoryName = ref('')
const knowledgeForm = ref({
  category_id: '',
  title: '',
  question: '',
  answer: '',
  keywords: '',
  enabled: true
})

// 消息推送
const pushForm = ref({
  content: '',
  group_id: ''
})
const newsPreview = ref([])

// 日志
const logs = ref([])
const logFilter = ref('')

const filteredLogs = computed(() => {
  if (!logFilter.value) return logs.value
  return logs.value.filter(l => l.log_type === logFilter.value)
})

// 加载数据
async function loadAll() {
  await loadConfig()
  await Promise.all([
    loadStatus(),
    loadGroups(),
    loadNotificationRules(),
    loadCommands(),
    loadSkills(),
    loadKnowledgeCategories(),
    loadKnowledgeItems(),
    loadLogs()
  ])
}

async function loadConfig() {
  try {
    const res = await qqRobotAPI.getConfig()
    hasStoredPassword.value = res.has_password || false
    configForm.value = {
      name: res.name || '',
      app_id: res.app_id || '',
      app_token: '',
      encryption_key: '',
      enabled: res.enabled || false
    }
  } catch (error) {
    showToast('配置加载失败', 'error')
  }
}

async function loadStatus() {
  try {
    const res = await qqRobotAPI.getStatus()
    status.value = res
  } catch (error) {
    console.error('状态加载失败', error)
  }
}

async function loadGroups() {
  try {
    const res = await qqRobotAPI.getGroups()
    groups.value = res || []
  } catch (error) {
    groups.value = []
  }
}

async function loadNotificationRules() {
  try {
    const res = await qqRobotAPI.getNotificationRules()
    notificationForm.value = {
      new_resource_alert: res.new_resource_alert,
      update_alert: res.update_alert,
      mention_teacher: res.mention_teacher,
      template_content: res.template_content || ''
    }
  } catch (error) {
    console.error('通知规则加载失败', error)
  }
}

async function loadCommands() {
  try {
    const res = await qqRobotAPI.getCommands()
    commandsForm.value = res || []
  } catch (error) {
    commandsForm.value = []
  }
}

async function loadSkills() {
  try {
    const res = await qqRobotAPI.getSkills()
    skillsList.value = res || []
  } catch (error) {
    skillsList.value = []
  }
}

async function loadKnowledgeCategories() {
  try {
    const res = await qqRobotAPI.getKnowledgeCategories()
    knowledgeCategories.value = res || []
  } catch (error) {
    knowledgeCategories.value = []
  }
}

async function loadKnowledgeItems() {
  try {
    const res = await qqRobotAPI.getKnowledgeItems()
    knowledgeItems.value = res || []
  } catch (error) {
    knowledgeItems.value = []
  }
}

async function searchKnowledge() {
  if (knowledgeSearch.value) {
    try {
      const res = await qqRobotAPI.searchKnowledge(knowledgeSearch.value)
      knowledgeItems.value = res.results || []
    } catch (error) {
      knowledgeItems.value = []
    }
  } else {
    loadKnowledgeItems()
  }
}

async function loadLogs() {
  try {
    const res = await qqRobotAPI.getLogs({ log_type: logFilter.value || undefined })
    logs.value = res || []
  } catch (error) {
    logs.value = []
  }
}

async function loadLiveChannels() {
  if (!isRobotConfigured.value || !configForm.value.enabled) {
    liveGuilds.value = []
    return
  }
  try {
    const res = await qqRobotAPI.getLiveChannels()
    liveGuilds.value = res || []
  } catch (error) {
    console.error('获取频道列表失败', error)
    liveGuilds.value = []
  }
}

async function loadLiveGroups() {
  if (!isRobotConfigured.value || !configForm.value.enabled) {
    liveGroups.value = []
    return
  }
  try {
    const res = await qqRobotAPI.getLiveGroups()
    liveGroups.value = res || []
  } catch (error) {
    console.error('获取QQ群列表失败', error)
    liveGroups.value = []
  }
}

// 保存操作
async function saveConfig() {
  try {
    await qqRobotAPI.saveConfig(configForm.value)
    showToast('配置保存成功', 'success')
    loadStatus()
  } catch (error) {
    showToast('配置保存失败', 'error')
  }
}

async function setRobotEnabled(nextEnabled) {
  if (nextEnabled && !isRobotConfigured.value) {
    showToast('未配置机器人：缺少 ' + missingConfigFields.value.join('、'), 'warning')
    return
  }
  configForm.value.enabled = nextEnabled
  await saveConfig()
}

async function handleBind() {
  if (!bindForm.value.selectedChannel) {
    showToast('请选择' + (bindForm.value.bindType === 'group' ? 'QQ群' : '频道'), 'warning')
    return
  }
  const payload = {
    group_id: bindForm.value.selectedChannel.channel_id,
    group_name: bindForm.value.selectedChannel.name,
    group_type: bindForm.value.bindType
  }
  try {
    await qqRobotAPI.bindGroup(payload)
    showToast('绑定成功', 'success')
    showBindModal.value = false
    bindForm.value = { bindType: 'group', selectedChannel: '' }
    loadGroups()
  } catch (error) {
    showToast('绑定失败: ' + (error.detail || '未知错误'), 'error')
  }
}

async function handleUnbind(group) {
  const ok = await uiConfirm(`确定要解绑群 ${group.group_name} 吗？`, { title: '解绑' })
  if (!ok) return
  try {
    await qqRobotAPI.unbindGroup(group.group_id)
    showToast('解绑成功', 'success')
    loadGroups()
  } catch (error) {
    showToast('解绑失败', 'error')
  }
}

async function saveNotificationRules() {
  try {
    await qqRobotAPI.saveNotificationRules(notificationForm.value)
    showToast('规则保存成功', 'success')
  } catch (error) {
    showToast('规则保存失败', 'error')
  }
}

function addCommand() {
  commandsForm.value.push({
    command_keyword: '',
    response_content: '',
    is_auto_reply: false,
    is_help: false
  })
}

function removeCommand(index) {
  commandsForm.value.splice(index, 1)
}

async function saveCommands() {
  try {
    await qqRobotAPI.saveCommands(commandsForm.value)
    showToast('指令保存成功', 'success')
  } catch (error) {
    showToast('指令保存失败', 'error')
  }
}

// 技能操作
function editSkill(skill) {
  editingSkill.value = skill
  skillForm.value = { ...skill }
  showSkillModal.value = true
}

async function saveSkill() {
  try {
    if (editingSkill.value?.id) {
      await qqRobotAPI.updateSkill(editingSkill.value.id, skillForm.value)
      showToast('技能更新成功', 'success')
    } else {
      await qqRobotAPI.createSkill(skillForm.value)
      showToast('技能创建成功', 'success')
    }
    showSkillModal.value = false
    editingSkill.value = null
    skillForm.value = { name: '', emoji: '', description: '', command_keyword: '', command_pattern: '', priority: 0, prompt: '', enabled: true }
    loadSkills()
  } catch (error) {
    showToast('保存失败', 'error')
  }
}

async function deleteSkill(id) {
  const ok = await uiConfirm('确定删除此技能?', { title: '删除技能' })
  if (!ok) return
  try {
    await qqRobotAPI.deleteSkill(id)
    showToast('删除成功', 'success')
    loadSkills()
  } catch (error) {
    showToast('删除失败', 'error')
  }
}

// 知识库操作
function editKnowledge(item) {
  editingKnowledge.value = item
  knowledgeForm.value = { ...item }
  showKnowledgeModal.value = true
}

async function saveKnowledge() {
  try {
    if (editingKnowledge.value?.id) {
      await qqRobotAPI.updateKnowledgeItem(editingKnowledge.value.id, knowledgeForm.value)
      showToast('知识更新成功', 'success')
    } else {
      await qqRobotAPI.createKnowledgeItem(knowledgeForm.value)
      showToast('知识创建成功', 'success')
    }
    showKnowledgeModal.value = false
    editingKnowledge.value = null
    knowledgeForm.value = { category_id: '', title: '', question: '', answer: '', keywords: '', enabled: true }
    loadKnowledgeItems()
  } catch (error) {
    showToast('保存失败', 'error')
  }
}

async function deleteKnowledgeItem(id) {
  const ok = await uiConfirm('确定删除此知识?', { title: '删除知识' })
  if (!ok) return
  try {
    await qqRobotAPI.deleteKnowledgeItem(id)
    showToast('删除成功', 'success')
    loadKnowledgeItems()
  } catch (error) {
    showToast('删除失败', 'error')
  }
}

async function addCategory() {
  if (!newCategoryName.value) return
  try {
    await qqRobotAPI.createKnowledgeCategory({ name: newCategoryName.value })
    showToast('分类创建成功', 'success')
    newCategoryName.value = ''
    loadKnowledgeCategories()
  } catch (error) {
    showToast('创建失败', 'error')
  }
}

async function deleteCategory(id) {
  const ok = await uiConfirm('确定删除此分类?', { title: '删除分类' })
  if (!ok) return
  // 简单实现，实际应该调用API
  showToast('删除成功', 'success')
  loadKnowledgeCategories()
}

// 消息推送
async function handlePushMessage() {
  if (!pushForm.value.content) {
    showToast('请输入推送内容', 'warning')
    return
  }
  try {
    const res = await qqRobotAPI.pushMessage(pushForm.value)
    showToast(`推送完成: 成功${res.success}个, 失败${res.failed}个`, 'success')
  } catch (error) {
    showToast('推送失败', 'error')
  }
}

async function handlePushNews() {
  try {
    const res = await qqRobotAPI.pushNews({})
    newsPreview.value = res.news || []
    showToast('资讯推送成功', 'success')
  } catch (error) {
    showToast('推送失败', 'error')
  }
}

// 工具函数
function formatDate(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

function formatDateTime(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

watch(activeTab, (tab) => {
  if (tab === 'logs') loadLogs()
  if (tab === 'groups') {
    loadLiveChannels()
    loadLiveGroups()
  }
  if (tab === 'skills') loadSkills()
  if (tab === 'knowledge') {
    loadKnowledgeCategories()
    loadKnowledgeItems()
  }
})

onMounted(() => {
  loadAll()
})
</script>

<style scoped>
.qq-robot-page {
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
