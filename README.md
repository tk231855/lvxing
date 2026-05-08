# 智能旅游助手 - 基于千问大模型和知识库

## 项目简介

这是一个智能旅游助手系统，基于**阿里云千问大模型(Qwen)**和**RAG(检索增强生成)**技术构建，可以帮助用户获取旅游目的地的相关信息，包括景点推荐、美食推荐、交通指南、住宿建议等。

## 核心功能

- **智能问答**：基于804条旅行数据知识库，回答用户关于旅游的问题
- **千问大模型**：使用阿里云百炼API的通义千问模型生成自然语言回答
- **知识库管理**：支持添加、删除、搜索自定义知识文档
- **RAG增强**：结合检索和生成，提供准确、丰富的旅游信息

## 技术架构

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│   用户界面   │───▶│  Flask后端   │───▶│  千问API    │
│  (Web界面)  │    │   (API层)    │    │ (LLM生成)   │
└─────────────┘    └──────────────┘    └─────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │   知识库系统  │
                   │  (804条数据)  │
                   └──────────────┘
```

## 项目结构

```
lvyou/
├── app.py                 # Flask Web应用主程序
├── qianwen.py            # 千问大模型调用模块
├── knowledge_qa.py       # 知识库问答系统
├── import_knowledge_base.py  # 数据导入工具
├── test_system.py        # 系统测试脚本
├── requirements.txt      # Python依赖
├── .env                  # 环境配置（API密钥）
├── .env.example         # 配置示例
├── knowledge_base/      # 知识库存储目录
│   └── metadata.json   # 804条旅行数据
└── templates/
    └── index.html      # 前端Web界面
```

## 快速开始

### 1. 环境要求

- Python 3.8+
- 阿里云百炼API密钥

### 2. 安装依赖

```bash
cd "D:/桌面/期末大作业py/lvyou"
python3.8 -m pip install -r requirements.txt
```

### 3. 配置API密钥

创建 `.env` 文件，填入你的阿里云百炼API密钥：

```env
DASHSCOPE_API_KEY=你的API密钥
MODEL_NAME=qwen-plus
```

> 获取API密钥：https://bailian.console.aliyun.com/

### 4. 运行应用

```bash
python3.8 app.py
```

### 5. 访问应用

打开浏览器访问：**http://localhost:5000**

## 使用指南

### 知识问答

在主界面输入你的旅游问题，例如：
- "凤凰古城有什么好玩的景点？"
- "阳朔有什么特色美食？"
- "去张家界需要注意什么？"
- "丽江古城住宿推荐"

系统会结合知识库和千问模型生成详细的回答。

### 知识库管理

在"知识管理"标签页中，你可以：
- 查看当前知识库中的所有文档
- 添加新的自定义文档
- 搜索知识库内容
- 删除不需要的文档

### 模型配置

在"模型配置"标签页中，你可以：
- 查看模型连接状态
- 测试模型功能
- 更换API密钥

## 测试系统

运行测试脚本验证所有功能：

```bash
python3.8 test_system.py
```

测试项目包括：
- 知识库加载（804条数据）
- 搜索功能
- 问答系统
- 千问模型连接
- 完整问答流程

## API接口

### 问答接口

```
POST /api/qa
Content-Type: application/json

{
    "question": "凤凰古城有什么好玩的？",
    "use_llm": true
}

Response:
{
    "success": true,
    "answer": "...",
    "sources": [...],
    "question": "...",
    "timestamp": "..."
}
```

### 知识库列表

```
GET /api/knowledge/list

Response:
{
    "success": true,
    "count": 804,
    "documents": [...]
}
```

### 添加文档

```
POST /api/knowledge/add
Content-Type: application/json

{
    "content": "文档内容...",
    "metadata": {"key": "value"}
}

Response:
{
    "success": true,
    "message": "Document added successfully"
}
```

### 模型状态

```
GET /api/model/status

Response:
{
    "success": true,
    "model_configured": true,
    "model_name": "qwen-plus",
    "knowledge_base_count": 804
}
```

### 测试模型

```
POST /api/model/test
Content-Type: application/json

{
    "question": "你好，请介绍一下自己"
}

Response:
{
    "success": true,
    "answer": "..."
}
```

## 知识库数据

知识库包含 **804条** 旅行数据，覆盖以下内容：

| 字段 | 说明 |
|------|------|
| 目的地 | 旅行目的地名称 |
| 交通安排 | 如何到达目的地 |
| 住宿推荐 | 推荐住宿选择 |
| 必打卡景点 | 必去的景点推荐 |
| 美食推荐 | 当地特色美食 |
| 实用小贴士 | 旅行注意事项 |
| 旅行感悟 | 旅行经验分享 |

## 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| DASHSCOPE_API_KEY | 阿里云百炼API密钥 | - |
| MODEL_NAME | 模型名称 | qwen-plus |

### 可用模型

- `qwen-turbo`: 快速响应，适合简单问题
- `qwen-plus`: 平衡模式，性能和效果兼顾
- `qwen-max`: 最佳效果，适合复杂问题

## 故障排除

### 问题1：API密钥未配置

**错误**：`API key not configured`

**解决**：在 `.env` 文件中设置 `DASHSCOPE_API_KEY`

### 问题2：知识库为空

**解决**：运行 `python3.8 import_knowledge_base.py` 导入数据

### 问题3：编码问题

**解决**：确保使用 Python 3.8+ 版本，并设置 UTF-8 编码

## 开发指南

### 添加新的数据源

1. 准备数据（Excel、CSV、JSON格式）
2. 修改 `import_knowledge_base.py` 脚本
3. 运行导入脚本
4. 知识库自动更新

### 自定义UI

前端代码位于 `templates/index.html`，使用原生 HTML/CSS/JavaScript，可以根据需要修改样式和交互。

### 扩展功能

可以添加以下功能：
- 用户认证
- 对话历史
- 多轮对话
- 收藏功能
- 分享功能

## 性能优化

- 知识库使用 JSON 文件存储，加载速度快
- 支持批量添加文档
- 搜索算法优化，支持中文分词
- 缓存机制，减少重复查询

## 安全注意事项

1. **API密钥保护**：不要将 `.env` 文件提交到代码仓库
2. **输入验证**：对用户输入进行验证，防止注入攻击
3. **错误处理**：捕获异常并返回友好的错误信息
4. **数据备份**：定期备份知识库数据

## 常见问题

**Q: 需要付费吗？**
A: 阿里云百炼API有免费额度，超出后按量计费。

**Q: 可以离线使用吗？**
A: 当前版本需要联网使用千问API。

**Q: 支持其他大模型吗？**
A: 可以扩展支持其他API，如OpenAI、Claude等。

**Q: 如何更新知识库？**
A: 使用 `import_knowledge_base.py` 脚本导入新数据。

## 联系方式

如有问题或建议，请联系开发者。

## 许可证

MIT License

---

**祝您使用愉快！祝旅途愉快！**
