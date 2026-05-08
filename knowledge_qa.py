# -*- coding: utf-8 -*-
"""
知识库问答系统 - 基于检索增强生成(RAG)的智能问答
支持JSON和CSV格式的知识库，支持对话记忆
"""
import os
import re
import json
import csv
import pandas as pd
from typing import List, Dict, Optional, Any
from pathlib import Path
from datetime import datetime


class Document:
    """文档类"""
    def __init__(self, id: str, content: str, metadata: Dict[str, Any] = None):
        self.id = id
        self.content = content
        self.metadata = metadata or {}


class KnowledgeBase:
    """知识库管理"""
    
    def __init__(self, base_dir: str = "./knowledge_base"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.documents = []
        self._load()
    
    def _load(self):
        """加载知识库"""
        metadata_file = self.base_dir / "metadata.json"
        
        if metadata_file.exists():
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.documents = [
                        Document(doc['id'], doc['content'], doc.get('metadata', {}))
                        for doc in data.get('documents', [])
                    ]
                    print(f"[OK] Loaded {len(self.documents)} documents from knowledge base")
            except Exception as e:
                print(f"[WARNING] Failed to load knowledge base: {e}")
                self.documents = []
    
    def save(self):
        """保存知识库"""
        metadata_file = self.base_dir / "metadata.json"
        
        data = {
            "documents": [
                {
                    "id": doc.id,
                    "content": doc.content,
                    "metadata": doc.metadata
                }
                for doc in self.documents
            ]
        }
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"[OK] Saved {len(self.documents)} documents to knowledge base")
    
    def add(self, id: str, content: str, metadata: Dict[str, Any] = None) -> Document:
        """添加文档"""
        # 检查是否已存在
        for i, doc in enumerate(self.documents):
            if doc.id == id:
                # 更新现有文档
                self.documents[i] = Document(id, content, metadata)
                return self.documents[i]
        
        # 添加新文档
        doc = Document(id, content, metadata)
        self.documents.append(doc)
        return doc
    
    def batch_add(self, documents: List[Dict]) -> int:
        """批量添加文档"""
        added_count = 0
        
        for doc_data in documents:
            self.add(
                id=doc_data.get('id', f'doc_{added_count}'),
                content=doc_data.get('content', ''),
                metadata=doc_data.get('metadata', {})
            )
            added_count += 1
        
        print(f"[OK] Batch added {added_count} documents")
        return added_count
    
    def delete(self, doc_id: str) -> bool:
        """删除文档"""
        for i, doc in enumerate(self.documents):
            if doc.id == doc_id:
                del self.documents[i]
                return True
        return False
    
    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词 - 简单有效版本"""
        # 移除标点和空格
        clean_text = re.sub(r'[,，。.!！?？\s]+', '', text)
        
        # 提取所有中文字符序列
        chinese_seqs = re.findall(r'[\u4e00-\u9fa5]+', clean_text)
        
        keywords = []
        for seq in chinese_seqs:
            # 对于每个中文字符串，提取2-4个字符的词组
            for i in range(len(seq)):
                for length in [4, 3, 2]:
                    if i + length <= len(seq):
                        word = seq[i:i+length]
                        keywords.append(word)
        
        # 去重
        keywords = list(set(keywords))
        
        return keywords if keywords else [text]
    
    def _is_valid_content(self, content: str) -> bool:
        """检查内容是否有效（长度过滤）"""
        if not content:
            return False
        
        content_clean = content.strip()
        
        # 过滤过短文本（小于15字）
        if len(content_clean) < 15:
            return False
        
        # 过滤纯标点和空格的文本
        text_only = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', '', content_clean)
        if len(text_only) < 10:
            return False
        
        return True

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """搜索相关文档 - 增强版（带内容过滤）"""
        if not self.documents:
            return []

        # 预处理查询
        query_clean = query.lower().strip()

        # 计算每个文档的匹配分数
        results = []

        for doc in self.documents:
            # 首先过滤内容质量
            if not self._is_valid_content(doc.content):
                continue
            
            score = 0
            matched_content = ""

            # 1. 目的地匹配（最高权重）
            destination = doc.metadata.get('destination', '')
            category = doc.metadata.get('category', '')

            # 完全匹配目的地
            if destination and (destination in query_clean or query_clean in destination):
                score += 50
                matched_content += f"[目的地匹配] {destination}\n"

            # 2. 问题类型匹配
            # 门票/费用相关
            if any(kw in query_clean for kw in ['门票', '多少钱', '价格', '收费', '费用', '票']):
                if category in ['ticket', '门票', '费用']:
                    score += 20
                    matched_content += "[门票费用] "

            # 美食相关
            if any(kw in query_clean for kw in ['吃', '美食', '小吃', '特产', '好吃']):
                if category in ['food', '美食', '小吃']:
                    score += 20
                    matched_content += "[美食] "

            # 景点相关
            if any(kw in query_clean for kw in ['景点', '好玩', '推荐', '必去']):
                if category in ['attraction', '景点', '推荐']:
                    score += 20
                    matched_content += "[景点] "

            # 交通相关
            if any(kw in query_clean for kw in ['交通', '怎么去', '路线', '高铁', '火车', '飞机']):
                if category in ['transport', '交通']:
                    score += 20
                    matched_content += "[交通] "

            # 住宿相关
            if any(kw in query_clean for kw in ['住宿', '酒店', '客栈', '住', '订房']):
                if category in ['hotel', '住宿']:
                    score += 20
                    matched_content += "[住宿] "

            # 3. 内容关键词匹配
            content_lower = doc.content.lower()
            query_words = self._extract_keywords(query)

            for word in query_words:
                word_lower = word.lower()
                # 精确匹配
                if word_lower in content_lower:
                    score += 5
                # 目的地模糊匹配
                if destination and word_lower in destination.lower():
                    score += 8

            # 4. 提取匹配的内容片段
            for keyword in query_words:
                keyword_lower = keyword.lower()
                if keyword_lower in content_lower:
                    # 找到匹配位置，提取上下文
                    idx = content_lower.find(keyword_lower)
                    start = max(0, idx - 30)
                    end = min(len(doc.content), idx + len(keyword) + 100)
                    snippet = doc.content[start:end]
                    if len(snippet) > 20:
                        matched_content = snippet

            if score > 0 or destination:
                results.append({
                    'id': doc.id,
                    'content': doc.content,
                    'metadata': doc.metadata,
                    'score': score + (20 if destination else 0)  # 有目的地信息的文档优先级更高
                })

        # 按分数排序
        results.sort(key=lambda x: x['score'], reverse=True)

        return results[:top_k]
    
    def get_all_documents(self) -> List[Dict]:
        """获取所有文档"""
        return [
            {
                'id': doc.id,
                'content': doc.content[:200] + '...' if len(doc.content) > 200 else doc.content,
                'metadata': doc.metadata
            }
            for doc in self.documents
        ]
    
    def count(self) -> int:
        """文档数量"""
        return len(self.documents)


class ConversationMemory:
    """对话记忆系统 - 管理多轮对话历史"""
    
    def __init__(self, max_history: int = 10, memory_file: str = "conversation_memory.json"):
        self.max_history = max_history
        self.memory_file = memory_file
        self.history: List[Dict[str, Any]] = []
        self.user_preferences: Dict[str, Any] = {
            "preferred_destinations": [],  # 用户偏好的目的地
            "interests": [],               # 兴趣标签（美食、景点等）
            "budget_level": None,          # 预算水平
            "travel_style": None,          # 旅行风格
        }
        self.load()
    
    def add_turn(self, user_message: str, assistant_message: str, extracted_info: Dict = None):
        """添加一轮对话"""
        turn = {
            "timestamp": datetime.now().isoformat(),
            "user": user_message,
            "assistant": assistant_message,
            "extracted_info": extracted_info or {}
        }
        self.history.append(turn)
        
        # 限制历史长度
        if len(self.history) > self.max_history:
            self.history.pop(0)
        
        # 提取用户偏好
        if extracted_info:
            self._update_preferences(extracted_info)
        
        self.save()
    
    def _update_preferences(self, info: Dict):
        """更新用户偏好"""
        if "destination" in info:
            dest = info["destination"]
            if dest not in self.user_preferences["preferred_destinations"]:
                self.user_preferences["preferred_destinations"].append(dest)
        
        if "interests" in info:
            for interest in info["interests"]:
                if interest not in self.user_preferences["interests"]:
                    self.user_preferences["interests"].append(interest)
        
        if "budget" in info:
            self.user_preferences["budget_level"] = info["budget"]
        
        if "style" in info:
            self.user_preferences["travel_style"] = info["style"]
    
    def get_context(self, last_n: int = 5) -> str:
        """获取最近对话上下文"""
        if not self.history:
            return ""
        
        context_parts = []
        for turn in self.history[-last_n:]:
            context_parts.append(f"用户: {turn['user']}")
            context_parts.append(f"助手: {turn['assistant'][:100]}...")  # 截断避免过长
        
        return "\n".join(context_parts)
    
    def get_preferences_summary(self) -> str:
        """获取用户偏好摘要"""
        parts = []
        if self.user_preferences["preferred_destinations"]:
            parts.append(f"偏好目的地: {', '.join(self.user_preferences['preferred_destinations'][-3:])}")
        if self.user_preferences["interests"]:
            parts.append(f"兴趣: {', '.join(self.user_preferences['interests'])}")
        if self.user_preferences["budget_level"]:
            parts.append(f"预算: {self.user_preferences['budget_level']}")
        return "; ".join(parts) if parts else "暂无偏好信息"
    
    def extract_destination_from_history(self) -> Optional[str]:
        """从历史对话中提取最近提到的目的地"""
        for turn in reversed(self.history):
            # 从用户消息中提取目的地
            user_msg = turn.get("user", "")
            extracted = turn.get("extracted_info", {})
            if "destination" in extracted:
                return extracted["destination"]
        return None
    
    def save(self):
        """保存记忆到文件"""
        data = {
            "history": self.history,
            "user_preferences": self.user_preferences,
            "last_updated": datetime.now().isoformat()
        }
        try:
            with open(self.memory_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[WARNING] Failed to save memory: {e}")
    
    def load(self):
        """从文件加载记忆"""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.history = data.get("history", [])
                self.user_preferences = data.get("user_preferences", self.user_preferences)
                print(f"[OK] Loaded {len(self.history)} conversation turns from memory")
            except Exception as e:
                print(f"[WARNING] Failed to load memory: {e}")
    
    def clear(self):
        """清空记忆"""
        self.history = []
        self.user_preferences = {
            "preferred_destinations": [],
            "interests": [],
            "budget_level": None,
            "travel_style": None,
        }
        self.save()


class KnowledgeQASystem:
    """知识问答系统 - 支持记忆"""
    
    def __init__(self, base_dir: str = "./knowledge_base"):
        self.knowledge_base = KnowledgeBase(base_dir)
        self.llm = None
        self.memory = ConversationMemory()
    
    def set_llm(self, llm):
        """设置LLM模型"""
        self.llm = llm
    
    def _extract_info_from_query(self, query: str) -> Dict[str, Any]:
        """从查询中提取关键信息"""
        info = {}
        query_lower = query.lower()
        
        # 提取目的地（常见旅游目的地）
        common_destinations = [
            "凤凰古城", "丽江", "大理", "阳朔", "张家界", "九寨沟", "黄山",
            "西湖", "乌镇", "西塘", "周庄", "平遥", "西安", "北京", "上海",
            "成都", "重庆", "厦门", "三亚", "昆明", "桂林", "拉萨", "苏州",
            "杭州", "南京", "武汉", "长沙", "青岛", "大连", "哈尔滨"
        ]
        for dest in common_destinations:
            if dest in query:
                info["destination"] = dest
                break
        
        # 提取兴趣标签
        interests = []
        if any(kw in query_lower for kw in ["吃", "美食", "小吃", "特产"]):
            interests.append("美食")
        if any(kw in query_lower for kw in ["景点", "玩", "游览", "风景"]):
            interests.append("景点")
        if any(kw in query_lower for kw in ["住", "酒店", "客栈", "住宿"]):
            interests.append("住宿")
        if any(kw in query_lower for kw in ["交通", "怎么去", "路线"]):
            interests.append("交通")
        if interests:
            info["interests"] = interests
        
        return info

    def _enhance_query_with_memory(self, query: str) -> str:
        """结合记忆增强查询"""
        # 检查是否是代词引用（如"那里"、"它"、"这个"等）
        reference_words = ["那里", "那边", "它", "这个", "那个", "当地", "那儿"]
        has_reference = any(word in query for word in reference_words)
        
        if has_reference:
            # 从历史中提取最近的目的地
            recent_dest = self.memory.extract_destination_from_history()
            if recent_dest:
                # 替换代词为具体目的地
                enhanced_query = query
                for word in reference_words:
                    enhanced_query = enhanced_query.replace(word, recent_dest)
                print(f"[Memory] Enhanced query: '{query}' -> '{enhanced_query}'")
                return enhanced_query
        
        return query

    def qa(self, query: str, use_llm: bool = True, top_k: int = 5, session_id: str = None) -> Dict[str, Any]:
        """
        问答接口 - 支持记忆
        
        Args:
            query: 用户问题
            use_llm: 是否使用LLM生成回答
            top_k: 检索的文档数量
            session_id: 会话ID（用于区分不同用户）
        
        Returns:
            包含回答和来源的字典
        """
        # 1. 提取查询中的信息
        extracted_info = self._extract_info_from_query(query)
        
        # 2. 结合记忆增强查询（处理代词引用）
        enhanced_query = self._enhance_query_with_memory(query)
        
        # 3. 检索相关文档
        sources = self.knowledge_base.search(enhanced_query, top_k=top_k)
        
        if not sources:
            answer = '抱歉，我在知识库中没有找到相关信息。'
            self.memory.add_turn(query, answer, extracted_info)
            return {
                'answer': answer,
                'sources': []
            }
        
        # 4. 构建带记忆的提示词
        if use_llm and self.llm:
            context = self._build_context(sources)
            prompt = self._build_prompt_with_memory(query, context, enhanced_query)
            
            try:
                answer = self.llm.chat(prompt)
                
                # 保存对话到记忆
                self.memory.add_turn(query, answer, extracted_info)
                
                return {
                    'answer': answer,
                    'sources': sources
                }
            except Exception as e:
                print(f"LLM error: {e}, falling back to retrieval mode")
                answer = self._format_retrieval_results(sources)
                self.memory.add_turn(query, answer, extracted_info)
                return {
                    'answer': answer,
                    'sources': sources
                }
        else:
            answer = self._format_retrieval_results(sources)
            self.memory.add_turn(query, answer, extracted_info)
            return {
                'answer': answer,
                'sources': sources
            }
    
    def _build_context(self, sources: List[Dict]) -> str:
        """构建上下文 - 按主题分类整理"""
        context_parts = []

        # 按目的地分组
        destinations = {}
        for source in sources:
            dest = source['metadata'].get('destination', '其他')
            if dest not in destinations:
                destinations[dest] = []
            destinations[dest].append(source['content'])

        # 整合每个目的地的信息
        for dest, contents in destinations.items():
            context_parts.append(f"【{dest}】")
            # 合并同一目的地的多个内容，避免重复
            combined = ""
            for content in contents:
                # 避免重复内容
                if content not in combined:
                    combined += "\n" + content
            context_parts.append(combined.strip())

        return "\n\n".join(context_parts)
    
    def _build_prompt(self, query: str, context: str) -> str:
        """构建提示词 - 强制基于知识库回答"""
        return f"""你是一个旅游助手，你的任务是根据提供的参考资料回答用户问题。

【核心规则 - 必须严格遵守】
1. 回答时必须使用参考资料中的原文信息
2. 只回答参考资料中包含的内容
3. 如果参考资料包含答案，直接用参考资料的内容回答
4. 回答格式要清晰，便于阅读
5. 【重要】禁止对碎片化短句做共性总结，必须优先使用详细、完整的参考内容作答
6. 【重要】不要编造、扩展或概括参考资料中没有的具体信息
7. 【重要】如果参考资料信息不完整，如实说明，不要自行补充

参考资料：
{context}

用户问题：{query}

请基于以上参考资料，用流畅的语言给出回答："""

    def _build_prompt_with_memory(self, query: str, context: str, enhanced_query: str = None) -> str:
        """构建带记忆的提示词"""
        # 获取对话历史和用户偏好
        conversation_context = self.memory.get_context(last_n=3)
        preferences = self.memory.get_preferences_summary()
        
        memory_section = ""
        if conversation_context:
            memory_section += f"\n【历史对话】\n{conversation_context}\n"
        if preferences and preferences != "暂无偏好信息":
            memory_section += f"\n【用户偏好】{preferences}\n"
        
        # 如果有查询增强，说明使用了记忆
        memory_note = ""
        if enhanced_query and enhanced_query != query:
            memory_note = f"\n（根据上下文，用户提到的'{query}'指的是'{enhanced_query}'）"
        
        return f"""你是一个旅游助手，你的任务是根据提供的参考资料回答用户问题。

【核心规则 - 必须严格遵守】
1. 回答时必须使用参考资料中的原文信息
2. 只回答参考资料中包含的内容
3. 如果参考资料包含答案，直接用参考资料的内容回答
4. 回答格式要清晰，便于阅读
5. 【重要】禁止对碎片化短句做共性总结，必须优先使用详细、完整的参考内容作答
6. 【重要】不要编造、扩展或概括参考资料中没有的具体信息
7. 【重要】如果参考资料信息不完整，如实说明，不要自行补充
8. 注意结合用户的对话历史和偏好给出个性化回答
{memory_section}
参考资料：
{context}

用户问题：{query}{memory_note}

请基于以上参考资料，用流畅的语言给出回答："""
    
    def _format_retrieval_results(self, sources: List[Dict]) -> str:
        """格式化检索结果 - 直接引用知识库内容"""
        if not sources:
            return "抱歉，我在知识库中没有找到相关信息。建议您换个问题，或者告诉我您想去哪个目的地旅游？"

        # 按目的地整理信息
        destinations_info = {}

        for result in sources:
            dest = result['metadata'].get('destination', '其他目的地')
            content = result['content']

            if dest not in destinations_info:
                destinations_info[dest] = []
            destinations_info[dest].append(content)

        # 构建回答
        answers = []

        for dest, contents in destinations_info.items():
            # 合并该目的地所有相关信息
            combined_content = "\n".join(contents)

            # 尝试提取与用户问题相关的具体信息
            answer_part = f"关于【{dest}】：\n{combined_content}"
            answers.append(answer_part)

        return "\n\n".join(answers)
    
    def add_document(self, content: str, metadata: Dict[str, Any] = None) -> bool:
        """添加文档"""
        import time
        doc_id = f"custom_{int(time.time() * 1000)}"
        
        self.knowledge_base.add(doc_id, content, metadata)
        self.knowledge_base.save()
        
        return True
    
    def clear_history(self):
        """清除对话历史和记忆"""
        self.memory.clear()
        
    def get_memory_status(self) -> Dict[str, Any]:
        """获取记忆状态"""
        return {
            "conversation_turns": len(self.memory.history),
            "user_preferences": self.memory.user_preferences,
            "recent_context": self.memory.get_context(last_n=2)
        }


# 全局实例
_qa_system = None

def get_qa_system(base_dir: str = "./knowledge_base") -> KnowledgeQASystem:
    """获取全局QA系统实例"""
    global _qa_system
    
    if _qa_system is None:
        _qa_system = KnowledgeQASystem(base_dir)
    
    return _qa_system
