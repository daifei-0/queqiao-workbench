# 鹊桥创作工作台（queqiao-workbench）

面向 **DeepSeek Harness (DSH) Desktop** 的一体化自媒体与电商视觉创作插件，内置 **鹊桥 AI（[queqiaoaiai.com](https://queqiaoaiai.com)）** 官方接口，开箱即用。

> 基于开源项目 [wm-1688/dsh-workbench](https://github.com/wm-1688/dsh-workbench) 按 MIT License 二次开发，保留全部 MIT 许可与第三方技能致谢（见 `LICENSE` 与 `SKILLS-CREDITS.md`）。

## 核心功能

- **一键登录鹊桥，自动绑定双分组令牌**
  - 首次打开自动弹出新用户欢迎引导，输入鹊桥账号密码即可 10 秒完成登录，无需手动复制粘贴 API Key。
  - 自动识别并复用（缺则按需创建）双分组令牌：**`生图(视频)分组`**（默认 `gpt-image-2.6`）与 **`国模分组(特价)`**（默认 `deepseek-v4.1-flash`），绝不重复建令牌。
  - 内置前后端防连点与防爆破保护（同 IP 连续 10 次密码错误永久封禁，解封/客服请联系鹊桥官方 QQ 群：**`538642822`**）。
- **电商商品图工作台（左操作 + 右画廊，自由拖拽分栏）**
  - 置顶大号商品图上传区（支持拖拽与 1~6 张多图上传），严格锁定上传商品主体，不串图。
  - 内置 **12 款跨境/国内电商套图风格模板**（白底主图拼图、尺寸参数图、材质特写图、核心卖点六宫格、工艺拆解图、性能特效图、容量对比图、多色 SKU 图、户外/办公/便携场景图、人体工学微距图），支持单张精修、多张批量生成与自定义长提示词自由出图。
  - 支持 **「✨ AI 生成卖点」** 一键调用文字模型产出结构化卖点与中/英文主图标题，支持点击大图预览、**二次编辑**、重生成、下载与删除。
- **369 种全中文风格库**
  - 369 种手绘/插画/摄影风格、170 种图型、36 种主题色全部汉化，卡片直接展示中文特征描述（底层生图提示词保持原样，不降质）。
- **抓爆款 & 写文章（默认免费公开源）**
  - 默认内置免费零密钥公开热榜采集器（今日头条 / 抖音 / 百度 / 微博），安装即用；也可在「设置」里随时切换 Redfox 付费源。

## 安装与使用

1. 确保已安装 DeepSeek Harness (DSH) Desktop（推荐 `0.2.2+`）与 Python 3.10+。
2. 克隆本仓库并安装到 DSH：
   ```bash
   git clone https://github.com/daifei-0/queqiao-workbench.git
   cd queqiao-workbench
   python install.py
   dsh plugin --profile desktop add .
   ```
3. 彻底退出并重新打开 DSH Desktop，在左侧栏点击 **「鹊桥创作工作台」**，按引导弹窗登录鹊桥账号即可开始使用。

## 技术文档与支持

- 完整架构、22 条 API 路由与二次开发规范见 [DEVELOPMENT.md](./DEVELOPMENT.md)。
- 鹊桥官网：[https://queqiaoaiai.com](https://queqiaoaiai.com)
- 官方交流与客服 QQ 群：**`538642822`**

## 开源协议

本项目代码遵循 [MIT License](./LICENSE)。内置技能归各自原作者所有，详见 [SKILLS-CREDITS.md](./SKILLS-CREDITS.md)。
