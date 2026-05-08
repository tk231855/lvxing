# -*- coding: utf-8 -*-
"""
导入Excel旅行数据到知识库 - 按类别拆分存储
"""
import os
import sys
import json
import re
import pandas as pd
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from knowledge_qa import KnowledgeBase


# 定义笼统、同质化的短语模式（需要过滤或替换的内容）
VAGUE_PATTERNS = [
    r"美食太多了",
    r"美食很多",
    r"美食丰富",
    r"吃的很多",
    r"有很多美食",
    r"美食众多",
    r"各种美食",
    r"应有尽有",
    r"数不胜数",
    r"多不胜数",
    r"不计其数",
    r"举不胜举",
    r"不一而足",
    r"非常多",
    r"特别多",
    r"很多",
    r"太多了",
    r"琳琅满目",
    r"目不暇接",
    r"多如牛毛",
    r"多得是",
    r"到处都是",
    r"随处可见",
    r"遍地都是",
    r"不胜枚举",
    r"无法一一列举",
    r"还有很多",
    r"诸如此类",
    r"这里就不一一介绍了",
    r"这里就不多说了",
    r"这里就不详细说了"
]

# 需要过滤的短句特征
LOW_QUALITY_PATTERNS = [
    r"^[^，。]{1,10}$",  # 少于10字且没有标点的短句
    r"^[\u4e00-\u9fa5]{1,15}$",  # 纯中文少于15字
    r"^(推荐|建议|可以|一定要|别忘了|记得|注意|小心)"  # 以建议词开头但无实质内容
]


def is_vague_content(content):
    """检查内容是否过于笼统"""
    content_clean = content.strip()
    
    # 检查是否匹配笼统模式
    for pattern in VAGUE_PATTERNS:
        if re.search(pattern, content_clean):
            return True
    
    return False


def is_low_quality_content(content):
    """检查内容质量是否过低"""
    content_clean = content.strip()
    
    # 字数检查：少于15字视为低质量
    if len(content_clean) < 15:
        return True
    
    # 检查是否匹配低质量模式
    for pattern in LOW_QUALITY_PATTERNS:
        if re.match(pattern, content_clean):
            return True
    
    # 检查是否主要是无意义的列举词
    meaningless_words = ["等等", "之类", "什么的", "等等等", "...", "……"]
    for word in meaningless_words:
        if content_clean.endswith(word) and len(content_clean) < 30:
            return True
    
    return False


def enhance_food_content(content, destination):
    """
    尝试增强美食内容，替换笼统描述为更具体的描述
    如果无法增强，返回空字符串表示应该丢弃
    """
    content_clean = content.strip()
    
    # 如果内容主要是笼统描述，尝试提取具体信息或标记为待丢弃
    vague_indicators = [
        "美食太多了", "美食很多", "美食丰富", "吃的很多",
        "有很多美食", "美食众多", "各种美食"
    ]
    
    for vague in vague_indicators:
        if vague in content_clean:
            # 检查是否有具体美食名称
            # 常见美食关键词
            food_keywords = [
                "火锅", "烧烤", "面条", "米粉", "米线", "馄饨", "饺子",
                "包子", "馒头", "饼", "粥", "汤", "鱼", "鸡", "鸭", "肉",
                "豆腐", "豆花", "凉粉", "凉皮", "串串", "麻辣烫", "酸辣粉",
                "臭豆腐", "糖油粑粑", "口味虾", "剁椒鱼头", "腊肉", "香肠",
                "米粉", "螺蛳粉", "过桥米线", "拉面", "刀削面", "热干面",
                "肉夹馍", "羊肉泡馍", "煎饼", "果子", "豆汁", "卤煮",
                "小笼包", "生煎", "汤包", "烧麦", "粽子", "汤圆", "月饼",
                "糕点", "酥饼", "桃酥", "麻花", "糖葫芦", "冰粉", "凉虾"
            ]
            
            has_specific_food = any(food in content_clean for food in food_keywords)
            
            if not has_specific_food:
                # 没有具体美食信息，丢弃此片段
                return ""
            
            # 有具体美食信息，移除笼统描述部分
            content_clean = re.sub(r"[^，。]*(?:" + "|".join(vague_indicators) + r")[^，。]*[，。]?", "", content_clean)
            content_clean = content_clean.strip()
            
            if len(content_clean) < 15:
                return ""
            
            return content_clean
    
    return content_clean


def clean_content(content, category, destination):
    """
    清理和增强内容
    返回清理后的内容，如果内容质量过低返回空字符串
    """
    if not content or not str(content).strip():
        return ""
    
    content_clean = str(content).strip()
    
    # 对美食类别进行特殊处理
    if category == 'food':
        content_clean = enhance_food_content(content_clean, destination)
        if not content_clean:
            return ""
    
    # 检查是否过于笼统
    if is_vague_content(content_clean):
        # 尝试保留具体信息部分
        # 移除笼统短语
        for pattern in VAGUE_PATTERNS:
            content_clean = re.sub(pattern, "", content_clean)
        content_clean = content_clean.strip()
        
        # 如果移除后内容太少，丢弃
        if len(content_clean) < 15:
            return ""
    
    # 检查内容质量
    if is_low_quality_content(content_clean):
        return ""
    
    # 清理多余的标点
    content_clean = re.sub(r"[，,]+", "，", content_clean)
    content_clean = re.sub(r"[。.]+", "。", content_clean)
    content_clean = re.sub(r"[;；]+", "；", content_clean)
    
    # 移除开头和结尾的无意义字符
    content_clean = content_clean.strip("，。； ")
    
    return content_clean


def create_documents_from_row(row, idx):
    """将一行数据拆分为多个独立文档片段，过滤低质量内容"""
    documents = []
    destination = row.get('目的地', '')
    
    if pd.isna(destination) or not destination:
        return documents
    
    dest_str = str(destination).strip()
    
    # 定义字段映射：字段名 -> (类别, 标题)
    field_mapping = {
        '交通安排': ('transport', '交通'),
        '住宿推荐': ('hotel', '住宿'),
        '必打卡景点': ('attraction', '景点'),
        '美食推荐': ('food', '美食'),
        '实用小贴士': ('tips', '小贴士'),
        '旅行感悟': ('experience', '体验')
    }
    
    for field_name, (category, title) in field_mapping.items():
        content = row.get(field_name, '')
        if pd.notna(content) and str(content).strip():
            # 清理和增强内容
            cleaned_content = clean_content(str(content), category, dest_str)
            
            # 过滤掉低质量内容
            if not cleaned_content or len(cleaned_content) < 15:
                continue
            
            # 创建独立文档片段
            doc_content = "【" + dest_str + "-" + title + "】\n" + cleaned_content
            doc = {
                "id": category + "_" + str(idx),
                "content": doc_content,
                "metadata": {
                    "destination": dest_str,
                    "category": category,
                    "title": title,
                    "original_length": len(str(content)),
                    "cleaned_length": len(cleaned_content)
                }
            }
            documents.append(doc)
    
    return documents


def main():
    print("=" * 60)
    print("  Travel Data Import Tool (Chunked)")
    print("=" * 60)
    
    # Excel文件路径
    excel_path = "D:/BaiduNetdiskDownload/travel_guide/travel_guide.xlsx"
    
    if not os.path.exists(excel_path):
        print("Error: Excel file not found at " + excel_path)
        return
    
    # 读取Excel文件
    print("\nReading Excel file: " + excel_path)
    df = pd.read_excel(excel_path)
    
    print("Found " + str(len(df)) + " travel records")
    print("Columns: " + ', '.join(df.columns.tolist()))
    
    # 创建文档列表（拆分为独立片段）
    all_documents = []
    
    for idx, row in df.iterrows():
        docs = create_documents_from_row(row, idx)
        all_documents.extend(docs)
    
    print("\nPrepared " + str(len(all_documents)) + " document chunks for import")
    print("  (from " + str(len(df)) + " original records)")
    
    # 统计各类别数量
    category_count = {}
    for doc in all_documents:
        cat = doc['metadata'].get('category', 'other')
        category_count[cat] = category_count.get(cat, 0) + 1
    
    print("\nCategory breakdown:")
    for cat, count in sorted(category_count.items()):
        print("  - " + cat + ": " + str(count))
    
    # 创建知识库（清空旧数据）
    print("\nInitializing knowledge base (clearing old data)...")
    kb = KnowledgeBase("./knowledge_base")
    kb.documents = []  # 清空旧文档
    
    # 批量添加文档
    print("Adding documents to knowledge base...")
    added_count = kb.batch_add(all_documents)
    
    # 保存知识库
    print("Saving knowledge base...")
    kb.save()
    
    print("\n" + "=" * 60)
    print("  Import Complete!")
    print("  Total chunks: " + str(len(all_documents)))
    print("  Saved to: ./knowledge_base")
    print("=" * 60)


if __name__ == "__main__":
    main()
