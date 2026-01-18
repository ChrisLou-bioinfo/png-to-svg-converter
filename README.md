# 🎨 PNG to SVG Converter

> 在线图片转矢量工具 - 将 PNG/JPG 图片转换为高质量可缩放的 SVG 矢量图

一个基于 Flask 的 Web 应用，使用 vtracer 引擎将光栅图像转换为矢量图形，支持多种质量预设和自动质量评估。

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ 特性

- 🚀 **快速转换** - 基于优化的 vtracer 算法
- 🎯 **多种预设** - Clean、Balanced、Detailed、Ultra 四种质量模式
- 📊 **质量评估** - SSIM、PSNR 多维度评估
- 📱 **响应式界面** - 现代化的拖拽上传界面
- 🐳 **Docker 部署** - 一键部署，开箱即用

## 🚀 快速开始

### 使用 Docker（推荐）

```bash
# 克隆项目
git clone https://github.com/yourusername/png-to-svg-converter.git
cd png-to-svg-converter/web_tool

# 启动服务
docker-compose up -d

# 访问 http://localhost:5000
```

### 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 运行应用
python app.py

# 访问 http://localhost:5000
```

## 📖 使用说明

1. **上传图片** - 点击或拖拽上传 PNG/JPG 图片（最大 50MB）
2. **选择预设** - 根据需求选择质量预设
3. **开始转换** - 点击转换按钮
4. **下载 SVG** - 转换完成后下载矢量图

## 🎛️ 质量预设

| 预设 | 描述 | 文件大小 | 适用场景 |
|------|------|----------|----------|
| **Clean** | 最小细节，扁平设计 | 最小 | Logo、图标、简单图形 |
| **Balanced** | 平衡质量与大小 | 中等 | 插图、图表（推荐） |
| **Detailed** | 高细节保留 | 较大 | 复杂图像、渐变 |
| **Ultra** | 超高质量 | 最大 | 打印质量、专业用途 |

## 📊 质量评估

转换完成后会显示以下质量指标：

- **综合评分** - 0-100 分，综合评估
- **SSIM** - 结构相似度 (0-1)，越接近 1 越好
- **PSNR** - 峰值信噪比 (dB)，越高越好
- **文件大小** - SVG 文件大小

## 🔧 技术栈

- **后端**: Flask 3.0
- **矢量化**: vtracer
- **图像处理**: Pillow, OpenCV
- **质量评估**: scikit-image (SSIM, PSNR)
- **前端**: 原生 JavaScript + CSS3
- **部署**: Docker + Docker Compose

## 📁 项目结构

```
web_tool/
├── app.py              # Flask 应用主文件
├── requirements.txt    # Python 依赖
├── Dockerfile         # Docker 配置
├── docker-compose.yml # Docker Compose 配置
├── static/            # 静态文件
│   ├── css/
│   └── js/
├── templates/         # HTML 模板
│   └── index.html
├── uploads/           # 上传文件目录
└── outputs/           # 输出 SVG 目录
```

## 🌐 API 接口

### POST /api/convert
上传并转换图片

**请求:**
- `file`: 图片文件
- `preset`: 质量预设
- `evaluate`: 是否评估质量

**响应:**
```json
{
  "job_id": "uuid",
  "status": "completed",
  "output_file": "output.svg",
  "metrics": {
    "ssim": 0.95,
    "psnr": 25.3,
    "score": 95.0
  }
}
```

### GET /api/status/<job_id>
获取任务状态

### GET /download/<filename>
下载 SVG 文件

### GET /api/presets
获取可用预设列表

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 🙏 致谢

- [vtracer](https://github.com/visioncortex/vtracer) - 核心矢量化引擎
- [scikit-image](https://scikit-image.org/) - 图像质量评估
- [Flask](https://flask.palletsprojects.com/) - Web 框架

## 📧 联系方式

- Issues: [GitHub Issues](https://github.com/yourusername/png-to-svg-converter/issues)

---

**⭐ 如果这个项目对你有帮助，请给个 Star！**
