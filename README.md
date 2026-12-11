# 鹊桥创作工作台（queqiao-workbench）

面向 **DeepSeek Harness (DSH) Desktop** 的一体化自媒体与电商视觉创作插件，内置 **鹊桥 AI（[queqiaoaiai.com](https://queqiaoaiai.com)）** 官方接口，开箱即用。

> 基于开源项目 [wm-1688/dsh-workbench](https://github.com/wm-1688/dsh-workbench) 按 MIT License 二次开发，保留全部 MIT 许可与第三方技能致谢（见 `LICENSE` 与 `SKILLS-CREDITS.md`）。

## 实拍界面与出图效果

![鹊桥创作工作台 · 电商商品图分栏界面](assets/shot-ecommerce-ui.jpg)

![实测生成电商套图：白底主图多角度拼图、尺寸规格参数图与重生成对比](assets/shot-ecommerce-outputs.jpg)

## 核心功能

- **一键登录鹊桥，自动绑定双分组令牌**
  - 首次打开自动弹出新用户欢迎引导，输入鹊桥账号密码即可 10 秒完成登录，无需手动复制粘贴 API Key。
  - 自动识别并复用（缺则按需创建）双分组令牌：**`生图(视频)分组`**（默认 `gpt-image-2.6`）与 **`国模分组(特价)`**（默认 `deepseek-v4.1-flash`），绝不重复建令牌。
  - 内置前后端防连点与防爆破保护（同 IP 连续 10 次密码错误永久封禁，解封/客服请联系鹊桥官方 QQ 群：**`538642822`**）。
- **全应用热更新 & 远程功能权限控制**
  - 右上角版本徽章与「设置」均内置 **一键热更新全部应用**，支持后续大改版甚至整套模块重构，更新前自动备份、失败自动回滚，严格保留用户配置、历史生图与草稿数据。
  - 优先从 **国内镜像**（`https://queqiaoaiai.com/downloads/queqiao-workbench-latest.json`）拉取版本与远程功能开关（Feature Flags），失败自动降级至 GitHub，离线时自动回退本地缓存。
- **电商商品图工作台（左操作 + 右画廊，自由拖拽分栏）**
  - 置顶大号商品图上传区（支持拖拽与 1~6 张多图上传），严格锁定上传商品主体，不串图。
  - 内置 **12 款跨境/国内电商套图风格模板**，支持单张精修、多张批量生成与自定义长提示词自由出图。
  - 支持 **「✨ AI 生成卖点」** 一键调用文字模型产出结构化卖点与中/英文主图标题，支持大图预览、**二次编辑**、重生成、下载与删除。
- **369 种全中文风格库 & 免费抓爆款**
  - 369 种风格、170 种图型、36 种主题色全中文展示；默认内置免费零密钥公开热榜采集器（今日头条 / 抖音 / 百度 / 微博），安装即用。

## 安装与使用（支持国内免 GitHub 安装）

确保已安装 DeepSeek Harness (DSH) Desktop（推荐 `0.2.2+`）与 Python 3.10+。

### 方式一：国内备用下载（无需访问 GitHub，推荐国内用户）

1. 直接下载最新离线压缩包：
   - **国内直链**：`https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip`
2. 解压到本地目录（例如 `queqiao-workbench`），在目录中执行：
   ```bash
   python install.py
   dsh plugin --profile desktop add .
   ```

### 方式二：GitHub 克隆安装

```bash
git clone https://github.com/daifei-0/queqiao-workbench.git
cd queqiao-workbench
python install.py
dsh plugin --profile desktop add .
```

安装完成后，彻底退出并重新打开 DSH Desktop，在左侧栏点击 **「鹊桥创作工作台」**，按引导弹窗登录鹊桥账号即可开始使用。后续升级只需在工作台右上角点击 **「一键热更新」** 即可。

### 给 AI 助手的一键安装提示词（直接复制发送给 DSH / Cursor / Claude）

```text
请帮我安装「鹊桥创作工作台（queqiao-workbench）」到 DeepSeek Harness (DSH) Desktop：
1. 优先尝试从国内备用镜像下载最新压缩包（无需访问 GitHub）：
   https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip
   如果国内镜像暂时不可用，再改用 GitHub 克隆：
   https://github.com/daifei-0/queqiao-workbench.git
2. 解压/克隆到本地目录后，依次执行：
   python install.py
   dsh plugin --profile desktop add .
3. 安装完成后提醒我彻底重启 DSH Desktop，打开左侧栏「鹊桥创作工作台」，在引导弹窗中登录鹊桥账号即可使用；后续可直接在工作台右上角点击一键热更新全部应用。
```

## 技术文档与支持

- 完整架构、23 条 API 路由、热更新与远程功能开关规范见 [DEVELOPMENT.md](./DEVELOPMENT.md)。
- 国内备用安装包：[https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip](https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip)
- 鹊桥官网：[https://queqiaoaiai.com](https://queqiaoaiai.com)
- 官方交流与客服 QQ 群：**`538642822`**

## 开源协议

本项目代码遵循 [MIT License](./LICENSE)。内置技能归各自原作者所有，详见 [SKILLS-CREDITS.md](./SKILLS-CREDITS.md)。
