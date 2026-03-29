<template>
  <div class="public-home">
    <!-- -hero Banner -->
    <section class="hero-banner">
      <div class="hero-content">
        <div class="hero-badge">广西警察学院 · 人工智能教学平台</div>
        <h1 class="hero-title">AI 警务实战教学平台</h1>
        <p class="hero-subtitle">融合超星学习通数据，打造智能化警务教学新体验</p>
        <div class="hero-actions">
          <button class="btn-primary" @click="$router.push('/login')">
            <i class="fas fa-sign-in-alt mr-2"></i>立即登录
          </button>
          <button class="btn-secondary">
            <i class="fas fa-info-circle mr-2"></i>了解更多
          </button>
        </div>
        <div class="hero-stats">
          <div class="stat-box">
            <span class="stat-number">60+</span>
            <span class="stat-text">覆盖学生</span>
          </div>
          <div class="stat-box">
            <span class="stat-number">30+</span>
            <span class="stat-text">实训项目</span>
          </div>
          <div class="stat-box">
            <span class="stat-number">1000+</span>
            <span class="stat-text">学习资源</span>
          </div>
        </div>
      </div>
      <div class="hero-visual">
        <div class="floating-card card-1">
          <i class="fas fa-brain text-3xl text-blue-500"></i>
          <span>AI 识别技术</span>
        </div>
        <div class="floating-card card-2">
          <i class="fas fa-shield-alt text-3xl text-green-500"></i>
          <span>智能安防</span>
        </div>
        <div class="floating-card card-3">
          <i class="fas fa-database text-3xl text-purple-500"></i>
          <span>大数据分析</span>
        </div>
      </div>
    </section>

    <!-- 核心功能展示 -->
    <section class="features-section">
      <h2 class="section-title">核心功能</h2>
      <div class="features-grid">
        <div class="feature-card">
          <div class="feature-icon bg-blue-50">
            <i class="fas fa-book-open text-blue-600"></i>
          </div>
          <h3>在线学习</h3>
          <p>同步超星学习通课程资源，支持视频、文档、测验等多种学习形式</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon bg-green-50">
            <i class="fas fa-file-upload text-green-600"></i>
          </div>
          <h3>作品提交</h3>
          <p>在线提交项目作品，教师审核后公开供全班下载学习</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon bg-purple-50">
            <i class="fas fa-chalkboard-teacher text-purple-600"></i>
          </div>
          <h3>在线答辩</h3>
          <p>支持视频答辩、项目演示、实时问答，完整记录答辩过程</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon bg-orange-50">
            <i class="fas fa-comments text-orange-600"></i>
          </div>
          <h3>课程论坛</h3>
          <p>发帖讨论、问题答疑，分享学习心得与项目经验</p>
        </div>
      </div>
    </section>

    <!-- 课程特色 -->
    <section class="highlight-section">
      <h2 class="section-title">课程特色</h2>
      <div class="highlight-grid">
        <div class="highlight-card">
          <div class="highlight-number">01</div>
          <h3>AI + 警务结合</h3>
          <p>将人工智能技术与警务实战深度融合，培养智能警务人才</p>
        </div>
        <div class="highlight-card">
          <div class="highlight-number">02</div>
          <h3>项目驱动教学</h3>
          <p>30+ 实训项目，涵盖图像识别、语音分析、情报分析等方向</p>
        </div>
        <div class="highlight-card">
          <div class="highlight-number">03</div>
          <h3>数据驱动评估</h3>
          <p>多维度数据采集，签到、作业、答辩自动计算总评成绩</p>
        </div>
      </div>
    </section>

    <!-- 公告通知 -->
    <section class="notice-section">
      <div class="notice-card">
        <div class="notice-header">
          <i class="fas fa-bullhorn text-blue-600"></i>
          <span class="font-bold">系统公告</span>
        </div>
        <div class="notice-list">
          <div class="notice-item">
            <span class="notice-tag">通知</span>
            <span class="notice-title">关于2026年春季学期答辩安排的通知</span>
            <span class="notice-date">2026-03-08</span>
          </div>
          <div class="notice-item">
            <span class="notice-tag">公告</span>
            <span class="notice-title">人工智能导论A课程作业提交截止时间延期</span>
            <span class="notice-date">2026-03-07</span>
          </div>
          <div class="notice-item">
            <span class="notice-tag">提醒</span>
            <span class="notice-title">期末成绩计算规则已更新，请教师及时确认</span>
            <span class="notice-date">2026-03-06</span>
          </div>
        </div>
      </div>
    </section>

    <!-- 页脚 -->
    <footer class="public-footer">
      <div class="footer-content">
        <div class="footer-info">
          <p>广西警察学院 信息技术中心 版权所有</p>
          <p>© 2023-2026 桂ICP备XXXXXXXX号-1</p>
        </div>
        <div class="footer-links">
          <a href="#">使用协议</a>
          <a href="#">隐私权政策</a>
          <a href="#">技术支持</a>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
</script>

<style scoped>
.public-home {
  min-height: 100vh;
  background: #f8fafc;
}

/* Hero Banner */
.hero-banner {
  background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%);
  padding: 80px 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 60px;
}

.hero-content {
  flex: 1;
  max-width: 600px;
}

.hero-badge {
  display: inline-block;
  padding: 6px 16px;
  background: rgba(255, 255, 255, 0.15);
  border-radius: 20px;
  color: #fff;
  font-size: 13px;
  margin-bottom: 20px;
}

.hero-title {
  font-size: 42px;
  font-weight: 700;
  color: #fff;
  margin-bottom: 16px;
  line-height: 1.2;
}

.hero-subtitle {
  font-size: 18px;
  color: rgba(255, 255, 255, 0.8);
  margin-bottom: 32px;
}

.hero-actions {
  display: flex;
  gap: 16px;
  margin-bottom: 48px;
}

.btn-primary {
  padding: 14px 32px;
  background: #fff;
  color: #2563eb;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.2);
}

.btn-secondary {
  padding: 14px 32px;
  background: transparent;
  color: #fff;
  border: 2px solid rgba(255, 255, 255, 0.5);
  border-radius: 8px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: #fff;
}

.hero-stats {
  display: flex;
  gap: 48px;
}

.stat-box {
  display: flex;
  flex-direction: column;
}

.stat-number {
  font-size: 32px;
  font-weight: 700;
  color: #fff;
}

.stat-text {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.7);
}

.hero-visual {
  position: relative;
  width: 400px;
  height: 300px;
}

.floating-card {
  position: absolute;
  background: #fff;
  padding: 20px 24px;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
  display: flex;
  align-items: center;
  gap: 16px;
  font-weight: 600;
  color: #1f2937;
  animation: float 3s ease-in-out infinite;
}

.card-1 {
  top: 20px;
  left: 0;
  animation-delay: 0s;
}

.card-2 {
  top: 100px;
  right: 0;
  animation-delay: 1s;
}

.card-3 {
  bottom: 20px;
  left: 60px;
  animation-delay: 2s;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

/* Features Section */
.features-section {
  padding: 80px 60px;
  background: #fff;
}

.section-title {
  font-size: 28px;
  font-weight: 700;
  color: #1f2937;
  text-align: center;
  margin-bottom: 48px;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 32px;
  max-width: 1200px;
  margin: 0 auto;
}

.feature-card {
  padding: 32px 24px;
  background: #f9fafb;
  border-radius: 12px;
  text-align: center;
  transition: all 0.3s;
}

.feature-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
}

.feature-icon {
  width: 64px;
  height: 64px;
  margin: 0 auto 20px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
}

.feature-card h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  margin-bottom: 12px;
}

.feature-card p {
  font-size: 14px;
  color: #6b7280;
  line-height: 1.6;
}

/* Highlight Section */
.highlight-section {
  padding: 80px 60px;
  background: #f9fafb;
}

.highlight-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 32px;
  max-width: 1200px;
  margin: 0 auto;
}

.highlight-card {
  background: #fff;
  padding: 40px 32px;
  border-radius: 12px;
  position: relative;
  transition: all 0.3s;
}

.highlight-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.08);
}

.highlight-number {
  font-size: 48px;
  font-weight: 700;
  color: #e5e7eb;
  position: absolute;
  top: 20px;
  right: 24px;
}

.highlight-card h3 {
  font-size: 20px;
  font-weight: 600;
  color: #1f2937;
  margin-bottom: 12px;
}

.highlight-card p {
  font-size: 14px;
  color: #6b7280;
  line-height: 1.6;
}

/* Notice Section */
.notice-section {
  padding: 60px;
  background: #fff;
}

.notice-card {
  max-width: 800px;
  margin: 0 auto;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  overflow: hidden;
}

.notice-header {
  padding: 16px 24px;
  background: #f9fafb;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 16px;
}

.notice-list {
  padding: 16px 0;
}

.notice-item {
  padding: 12px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: background 0.2s;
}

.notice-item:hover {
  background: #f9fafb;
}

.notice-tag {
  padding: 2px 8px;
  background: #dbeafe;
  color: #2563eb;
  font-size: 12px;
  border-radius: 4px;
}

.notice-title {
  flex: 1;
  font-size: 14px;
  color: #374151;
}

.notice-date {
  font-size: 12px;
  color: #9ca3af;
}

/* Footer */
.public-footer {
  background: #1e3a5f;
  padding: 32px 60px;
}

.footer-content {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.footer-info p {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.7);
  margin: 4px 0;
}

.footer-links {
  display: flex;
  gap: 24px;
}

.footer-links a {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.7);
  text-decoration: none;
  transition: color 0.2s;
}

.footer-links a:hover {
  color: #fff;
}
</style>
