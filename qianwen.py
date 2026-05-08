# -*- coding: utf-8 -*-
"""
千问(Qianwen)大模型调用模块
支持阿里云百炼API(DashScope)
"""
import os
import json
import requests
from typing import Optional, List, Dict, Any


class QianwenModel:
    """千问大模型调用类"""
    
    def __init__(self, api_key: Optional[str] = None, model_name: str = "qwen-plus"):
        """
        初始化千问模型
        
        Args:
            api_key: 阿里云百炼API密钥
            model_name: 模型名称 (qwen-turbo, qwen-plus, qwen-max)
        """
        # 优先使用传入的API Key，否则从环境变量获取
        self.api_key = api_key or os.getenv('DASHSCOPE_API_KEY', '')
        self.model_name = model_name
        self.api_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    
    def is_configured(self) -> bool:
        """检查是否已配置"""
        return bool(self.api_key)
    
    def chat(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2000) -> str:
        """
        发送对话请求
        
        Args:
            prompt: 输入提示词
            temperature: 温度参数，控制随机性
            max_tokens: 最大生成token数
        
        Returns:
            模型生成的回复文本
        """
        if not self.api_key:
            raise ValueError("API key not configured")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": self.model_name,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                error_msg = f"API request failed: {response.status_code}"
                if response.text:
                    error_msg += f" - {response.text}"
                raise Exception(error_msg)
        
        except requests.exceptions.Timeout:
            raise Exception("Request timeout")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Request error: {str(e)}")
    
    def chat_with_history(self, prompt: str, history: List[Dict[str, str]], 
                         temperature: float = 0.7, max_tokens: int = 2000) -> str:
        """
        带历史的对话请求
        
        Args:
            prompt: 当前输入
            history: 对话历史 [{"role": "user"/"assistant", "content": "..."}]
            temperature: 温度参数
            max_tokens: 最大token数
        
        Returns:
            模型回复
        """
        if not self.api_key:
            raise ValueError("API key not configured")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        messages = []
        for item in history:
            messages.append({
                "role": item["role"],
                "content": item["content"]
            })
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                error_msg = f"API request failed: {response.status_code}"
                if response.text:
                    error_msg += f" - {response.text}"
                raise Exception(error_msg)
        
        except Exception as e:
            raise Exception(f"Chat error: {str(e)}")
    
    def knowledge_qa(self, query: str, context: str) -> str:
        """
        知识问答接口 - 严格基于知识库内容

        Args:
            query: 用户问题
            context: 上下文/参考资料

        Returns:
            生成的答案
        """
        prompt = f"""你是一个专业的旅游助手。请严格按照以下参考资料的内容回答用户问题。

【重要规则】
1. 必须完全基于参考资料中的信息回答，不要添加参考资料之外的信息
2. 如果参考资料中有多个相关内容，请整合后回答
3. 如果参考资料中的信息不足以完整回答，请基于已有信息回答
4. 回答要自然、流畅，像和朋友聊天一样
5. 善用参考资料中的具体数据（价格、时间、距离等）

参考资料：
{context}

用户问题：{query}

请给出回答："""

        return self.chat(prompt)
    
    def test_connection(self) -> Dict[str, Any]:
        """
        测试API连接
        
        Returns:
            测试结果字典
        """
        if not self.api_key:
            return {
                "success": False,
                "message": "API key not configured"
            }
        
        try:
            # 发送一个简单的测试请求
            response = self.chat("你好，请简单介绍一下自己。", max_tokens=100)
            return {
                "success": True,
                "message": "Connection successful",
                "response": response
            }
        except Exception as e:
            return {
                "success": False,
                "message": str(e)
            }


# 全局实例
_qianwen_model = None

def get_qianwen_model() -> QianwenModel:
    """获取全局千问模型实例"""
    global _qianwen_model
    
    if _qianwen_model is None:
        _qianwen_model = QianwenModel()
    
    return _qianwen_model
