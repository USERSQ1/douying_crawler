// 任务元数据（与后端 backend/manager.py 的 TASK_DEFS 保持一致）。
// 前端用它做兜底：即使后端未启动，也能渲染出 5 张采集卡片；
// 后端在线时则以 /api/tasks 返回为准。
export const FALLBACK_TASKS = [
  {
    id: 'video_info',
    name: '关键词采集视频',
    icon: '📹',
    description: '按关键词抓取视频信息（作者/点赞/评论等）',
    params: [
      { key: 'keyword', label: '关键词', type: 'text', required: true },
      { key: 'max_pages', label: '最大页数', type: 'number', default: 50 },
    ],
  },
  {
    id: 'user_info',
    name: '关键词采集用户',
    icon: '👤',
    description: '按关键词抓取用户信息（昵称/简介/概览）',
    params: [
      { key: 'keyword', label: '用户名/关键词', type: 'text', required: true },
      { key: 'page', label: '爬取页数', type: 'number', default: 1 },
    ],
  },
  {
    id: 'comment_keyword',
    name: '关键词采集评论',
    icon: '🔍',
    description: '按关键词搜索视频，逐个抓取评论',
    params: [
      { key: 'keyword', label: '搜索关键词', type: 'text', required: true },
      { key: 'scroll_video', label: '视频列表滚动次数', type: 'number', default: 5 },
      { key: 'scroll_comment', label: '评论区滚动次数', type: 'number', default: 5 },
      { key: 'x', label: 'X 坐标', type: 'number', default: 2761 },
      { key: 'y', label: 'Y 坐标', type: 'number', default: 584 },
    ],
  },
  {
    id: 'danmaku',
    name: '直播弹幕采集',
    icon: '💬',
    description: '按直播链接抓取实时弹幕',
    params: [
      { key: 'live_url', label: '直播链接', type: 'text', required: true, default: 'https://live.douyin.com/444241438327' },
    ],
  },
  {
    id: 'comment_video',
    name: '单视频评论',
    icon: '🎬',
    description: '按视频链接抓取单个视频的评论',
    params: [
      { key: 'url', label: '视频链接', type: 'text', required: true },
      { key: 'name', label: '文件名', type: 'text', default: '单视频评论' },
      { key: 'page', label: '滚动次数', type: 'number', default: 5 },
      { key: 'x', label: 'X 坐标', type: 'number', default: 2761 },
      { key: 'y', label: 'Y 坐标', type: 'number', default: 584 },
    ],
  },
]
