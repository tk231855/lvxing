# -*- coding: utf-8 -*-
"""
智能旅游助手 - Flask Web应用
基于千问大模型和知识库的RAG问答系统
"""
import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from knowledge_qa import KnowledgeQASystem, KnowledgeBase
from qianwen import QianwenModel

# 加载.env文件
load_dotenv()

# 创建Flask应用
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'travel-assistant-secret-key-2024')

# 初始化组件
qa_system = None
qianwen_model = None

def get_qa_system():
    """获取QA系统实例"""
    global qa_system
    if qa_system is None:
        qa_system = get_qa_system_instance()
    return qa_system

def get_qa_system_instance():
    """创建QA系统实例"""
    global qianwen_model
    
    qa = KnowledgeQASystem("./knowledge_base")
    
    # 初始化千问模型
    qianwen_model = QianwenModel()
    if qianwen_model.is_configured():
        qa.set_llm(qianwen_model)
        print("[OK] Qianwen model initialized")
    else:
        print("[WARNING] Qianwen API key not configured")
    
    return qa

def init_app():
    """初始化应用"""
    global qa_system, qianwen_model
    
    print("=" * 60)
    print("  Intelligent Travel Assistant")
    print("  Powered by Qianwen LLM + Knowledge Base")
    print("=" * 60)
    
    # 检查API密钥
    api_key = os.getenv('DASHSCOPE_API_KEY', '')
    if api_key:
        masked_key = api_key[:8] + "****" + api_key[-4:] if len(api_key) > 12 else "****"
        print(f"[OK] API Key detected: {masked_key}")
    else:
        print("[WARNING] API Key not found in environment variable DASHSCOPE_API_KEY")
        print("[INFO] You can:")
        print("       1. Set DASHSCOPE_API_KEY environment variable")
        print("       2. Use POST /api/model/configure to set API key at runtime")
        print("       3. The system will work in retrieval-only mode without LLM")
    
    # 初始化QA系统
    qa_system = get_qa_system_instance()
    
    # 统计信息
    kb = KnowledgeBase("./knowledge_base")
    print(f"[OK] Knowledge base loaded: {kb.count()} documents")
    
    # 模型状态
    if qianwen_model and qianwen_model.is_configured():
        print(f"[OK] LLM model ({qianwen_model.model_name}) is ready")
    else:
        print("[INFO] LLM model not configured - running in retrieval-only mode")
    
    print("=" * 60)

@app.route('/')
def index():
    """主页"""
    return render_template('index.html')

@app.route('/api/qa', methods=['POST'])
def qa():
    """
    问答接口
    
    Request Body:
        {
            "question": "用户问题",
            "use_llm": true/false
        }
    
    Response:
        {
            "success": true/false,
            "answer": "回答内容",
            "sources": [...],
            "error": "错误信息" (如果有)
        }
    """
    try:
        data = request.get_json()
        
        if not data or 'question' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing question parameter'
            })
        
        question = data['question'].strip()
        use_llm = data.get('use_llm', True)
        
        if not question:
            return jsonify({
                'success': False,
                'error': 'Question cannot be empty'
            })
        
        # 执行问答
        qa = get_qa_system()
        result = qa.qa(question, use_llm=use_llm)
        
        return jsonify({
            'success': True,
            'answer': result['answer'],
            'sources': result['sources'],
            'question': question,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/knowledge/list', methods=['GET'])
def list_knowledge():
    """
    获取知识库文档列表
    
    Response:
        {
            "success": true,
            "count": 文档数量,
            "documents": [...]
        }
    """
    try:
        kb = KnowledgeBase("./knowledge_base")
        documents = kb.get_all_documents()
        
        return jsonify({
            'success': True,
            'count': len(documents),
            'documents': documents
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/knowledge/add', methods=['POST'])
def add_knowledge():
    """
    添加知识库文档
    
    Request Body:
        {
            "content": "文档内容",
            "metadata": {"key": "value"}
        }
    
    Response:
        {
            "success": true/false,
            "message": "..."
        }
    """
    try:
        data = request.get_json()
        
        if not data or 'content' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing content parameter'
            })
        
        content = data['content']
        metadata = data.get('metadata', {})
        
        qa = get_qa_system()
        success = qa.add_document(content, metadata)
        
        return jsonify({
            'success': success,
            'message': 'Document added successfully' if success else 'Failed to add document'
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/knowledge/search', methods=['POST'])
def search_knowledge():
    """
    搜索知识库
    
    Request Body:
        {
            "query": "搜索关键词",
            "top_k": 5
        }
    
    Response:
        {
            "success": true,
            "results": [...]
        }
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing query parameter'
            })
        
        query = data['query']
        top_k = data.get('top_k', 5)
        
        kb = KnowledgeBase("./knowledge_base")
        results = kb.search(query, top_k=top_k)
        
        return jsonify({
            'success': True,
            'count': len(results),
            'results': results
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/model/status', methods=['GET'])
def model_status():
    """
    获取模型状态
    
    Response:
        {
            "success": true,
            "model_configured": true/false,
            "model_name": "模型名称",
            "knowledge_base_count": 文档数量
        }
    """
    try:
        global qianwen_model
        
        if qianwen_model is None:
            qianwen_model = QianwenModel()
        
        kb = KnowledgeBase("./knowledge_base")
        
        return jsonify({
            'success': True,
            'model_configured': qianwen_model.is_configured(),
            'model_name': qianwen_model.model_name,
            'knowledge_base_count': kb.count()
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/model/test', methods=['POST'])
def model_test():
    """
    测试模型连接
    
    Request Body:
        {
            "question": "测试问题"
        }
    
    Response:
        {
            "success": true/false,
            "answer": "模型回答",
            "error": "错误信息" (如果有)
        }
    """
    try:
        data = request.get_json()
        question = data.get('question', '你好，请介绍一下自己')
        
        global qianwen_model
        
        if qianwen_model is None:
            qianwen_model = QianwenModel()
        
        if not qianwen_model.is_configured():
            return jsonify({
                'success': False,
                'error': 'Qianwen API key not configured. Please set DASHSCOPE_API_KEY in .env file.'
            })
        
        answer = qianwen_model.chat(question)
        
        return jsonify({
            'success': True,
            'answer': answer,
            'question': question
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/model/configure', methods=['POST'])
def model_configure():
    """
    配置模型
    
    Request Body:
        {
            "api_key": "API密钥",
            "model_name": "模型名称"
        }
    
    Response:
        {
            "success": true/false,
            "message": "..."
        }
    """
    try:
        data = request.get_json()
        
        api_key = data.get('api_key', '').strip()
        model_name = data.get('model_name', 'qwen-plus').strip()
        
        if not api_key:
            return jsonify({
                'success': False,
                'error': 'API key is required'
            })
        
        # 保存到环境变量
        os.environ['DASHSCOPE_API_KEY'] = api_key
        
        # 更新全局模型实例
        global qianwen_model, qa_system
        qianwen_model = QianwenModel(api_key=api_key, model_name=model_name)
        
        if qa_system:
            qa_system.set_llm(qianwen_model)
        
        # 测试连接
        test_result = qianwen_model.test_connection()
        
        return jsonify({
            'success': test_result['success'],
            'message': test_result['message'],
            'test_response': test_result.get('response', '')
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/statistics', methods=['GET'])
def statistics():
    """
    获取系统统计信息
    
    Response:
        {
            "success": true,
            "knowledge_base_count": 文档数量,
            "model_configured": true/false,
            "model_name": "模型名称"
        }
    """
    try:
        kb = KnowledgeBase("./knowledge_base")
        global qianwen_model
        
        if qianwen_model is None:
            qianwen_model = QianwenModel()
        
        return jsonify({
            'success': True,
            'knowledge_base_count': kb.count(),
            'model_configured': qianwen_model.is_configured(),
            'model_name': qianwen_model.model_name
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/memory/status', methods=['GET'])
def memory_status():
    """
    获取记忆状态
    
    Response:
        {
            "success": true,
            "conversation_turns": 对话轮数,
            "user_preferences": 用户偏好,
            "recent_context": 最近对话
        }
    """
    try:
        qa = get_qa_system()
        status = qa.get_memory_status()
        
        return jsonify({
            'success': True,
            **status
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/memory/clear', methods=['POST'])
def memory_clear():
    """
    清除对话记忆
    
    Response:
        {
            "success": true,
            "message": "记忆已清除"
        }
    """
    try:
        qa = get_qa_system()
        qa.clear_history()
        
        return jsonify({
            'success': True,
            'message': '对话记忆已清除'
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

# 错误处理
@app.errorhandler(404)
def not_found(e):
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# 启动应用
if __name__ == '__main__':
    # 初始化应用
    init_app()
    
    # 启动Flask开发服务器
    print("\n[INFO] Starting Flask server...")
    print("[INFO] Access the application at: http://localhost:5000")
    print("[INFO] Press Ctrl+C to stop the server\n")
    
    app.run(
        host='0.0.0.0',
        port=5001,
        debug=True,
        use_reloader=False
    )
