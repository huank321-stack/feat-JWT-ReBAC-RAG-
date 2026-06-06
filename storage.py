import uuid
import logging
from typing import List,Dict,Callable,Tuple
import chromadb
from chromadb.utils import embedding_functions
from models import Document

logging.basicConfig(level=logging.INFO)

class PythonVectorStore:
    def __init__(self):
        # 初始化ChromaDB
        # self.client = chromadb.EphemeralClient()
        self.client = chromadb.PersistentClient(path="./data/chroma_db")

        #指定向量生成模型，直接连接本地的ollama
        self.embedding_functions = embedding_functions.OllamaEmbeddingFunction(
            url = "http://localhost:11434",
            model_name = "nomic-embed-text"
        )

        # 建立一个名为“project_secrets”的向量集合
        self.collection = self.client.get_or_create_collection(
            name = "project_secrets",
            embedding_function = self.embedding_functions
        )

        # 安全边界常量
        self.INITIAL_MULTIPLIER = 2
        self.GROWTH_FACTOR = 2
        self.MAX_ATTEMPTS = 10

    # def add_document(self,doc: Document):
    #     if not doc.id:
    #         doc.id = str(uuid.uuid4())
    #
    #     metadata = doc.metadata if doc.metadata else {}
    #     metadata["title"] = doc.title
    #
    #     self.collection.add(
    #         ids = [doc.id],
    #         documents = [doc.content],
    #         metadatas = [metadata]
    #     )
    #     return doc.id

    def upsert_document(self, doc: Document):
        """⚡ 商業級 Upsert：如果文件 ID 已存在則安全覆蓋更新，不存在則新增，完美防止重複數據"""
        if not doc.id:
            doc.id = str(uuid.uuid4())

        metadata = doc.metadata if doc.metadata else {}
        metadata["title"] = doc.title

        # 將原本的 .add() 升級為官方的 .upsert()
        self.collection.upsert(
            ids=[doc.id],
            documents=[doc.content],
            metadatas=[metadata]
        )
        return doc.id

    def search_similar_with_filter(
            self,
            query_text: str,
            top_k: int,
            auth_filter: Callable[[str,dict],bool]) -> List[Document]:
                return self._search_recursive(query_text, top_k, auth_filter,self.INITIAL_MULTIPLIER,0)

    def _search_recursive(
            self,
            query_text: str,
            top_k: int,
            auth_filter: Callable[[str,dict],bool],
            multiplier: int,
            attempt: int)->List[Document]:
                if attempt > self.MAX_ATTEMPTS:
                    logging.warning(f"已到最大重试次数{self.MAX_ATTEMPTS}，强行中断搜索并返回现有结果")
                    candidates = self.query_database(query_text,limit=top_k * multiplier)
                    return self._apply_filter(candidates,auth_filter)[:top_k]

                candidate_count = top_k * multiplier
                candidates = self._query_database(query_text,limit=candidate_count)

                filtered_docs = self._apply_filter(candidates,auth_filter)

                if len(filtered_docs)>=top_k or len(candidates) < candidate_count:
                    return filtered_docs[:top_k]

                new_multiplier = multiplier * self.GROWTH_FACTOR
                logging.info(f"权限过滤后的文件不够（{len(filtered_docs)}/{top_k}）"
                             f"正在将Multiplier从{multiplier}翻倍至{new_multiplier},扩大搜索池子至{top_k * new_multiplier}篇文章")

                return self._search_recursive(query_text,top_k,auth_filter,new_multiplier,attempt+1)


    def _query_database(self,query_text: str,limit: int) -> List[Document]:
        """"辅助函数: 封装ChromaDB的底层查询语法"""
        results = self.collection.query(
            query_texts=[query_text],
            n_results=limit
        )

        documents = []
        if not results or 'ids' not in results or not results['ids'] or len(results['ids']) == 0:
            return documents

        for i in range(len(results['ids'][0])):
            doc = Document(
                id = results['ids'][0][i],
                content = results['documents'][0][i],
                title = results['metadatas'][0][i].get("title",""),
                metadata = results['metadatas'][0][i]
            )
            documents.append(doc)

        return documents

    # def _apply_filter(self,candidates: List[Document],auth_filter: Callable[[str,dict],bool]) -> List[Document]:
    #     return [doc for doc in candidates if auth_filter(doc.id,doc.metadata)]
    def _apply_filter(self, candidates: List[Document], auth_filter: Callable[[str, dict], bool]) -> List[
        Document]:
        """輔助函數：利用傳入的非同步安檢閘門，對候選列表進行遠端圖遍歷過濾"""
        filtered = []
        for doc in candidates:
            # ⚡ 加上 await 呼叫安檢閘門，去跟 Docker 裡的 OpenFGA 連線校驗！
            if auth_filter(doc.id, doc.metadata):
                filtered.append(doc)
        return filtered