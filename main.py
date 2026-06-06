import os
import uvicorn
import ollama
from fastapi import FastAPI,Header,HTTPException,Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from fastapi.testclient import TestClient

from models import QueryRequest,QueryResponse,Document
from permissions import MockPermissionService
from storage import PythonVectorStore
import auth  # ⚡ 匯入剛剛寫好的 JWT 認證模組

# app = FastAPI(title="ReBAc Powered RAG - Python Version (project Confidentiality)")
app = FastAPI(title="ReBAC + JWT Powered RAG - Python Version")
vector_store = PythonVectorStore()
perm_service = MockPermissionService()


# 定義一個全新的數據模型：用戶登入請求格式
class LoginRequest(BaseModel):
    username: str
    password: str

def inject_confidential_document():
    print("\n=======================================================")
    print("📥 正在向系統寫入大廠跨國專案研發機密資產...")
    print("=======================================================")


    docs = [
        Document(
            id="doc-alpha-001",  # ⚡ 關鍵：給予固定不變的 ID 認證
            title="Project Alpha - 自動駕駛核心軌跡預測演算法",
            content="專案代號: Alpha。核心資產: 採用多模態Transformer架構進行自動駕駛軌跡預測。目前核心多車協同碰撞避免演算法已通過路測，最終代碼已編譯封裝。預計年內部署上車。",
            metadata={"project": "Alpha-Code"}
        ),
        Document(
            id="doc-alpha-002",  # ⚡ 關鍵：固定 ID
            title="Project Alpha - 商業落地與供應鏈定價保密協議",
            content="專案代號: Alpha。商務機密: 與頂級車企簽署的排他性供應協議。首批搭載晶片的車型定價策略已確定，單車授權費用為 $1,200 美元。",
            metadata={"project": "Alpha-Code"}
        ),
        Document(
            id="doc-beta-001",  # ⚡ 關鍵：固定 ID
            title="Project Beta - 下一代晶片製程架構設計圖",
            content="專案代號: Beta。核心資產: 採用3nm先進製程的AI推理晶片架構圖。神經網絡加速單元（NPU）設計已完成，核心流片預算為 $3,500 萬美元。",
            metadata={"project": "Beta-Code"}
        ),
        Document(
            id="doc-gamma-001",  # ⚡ 關鍵：固定 ID
            title="Project Gamma - 量子計算編譯器底層原始碼",
            content="專案代號: Gamma。核心資產: 基於量子糾纏糾錯拓撲的全新編譯器原始碼。目前已實現對 50 個超導量子位元的穩定控制與邏輯門映射。",
            metadata={"project": "Gamma-Code"}
        )
    ]

    for doc in docs:
        doc_id = vector_store.upsert_document(doc)

        if "Alpha" in doc.title:
            # 3. ⚡ 檢查這裏有沒有 await！
            perm_service.set_document_access("alice", doc_id, True)
            perm_service.set_document_access("peter", doc_id, True)
        elif "Beta" in doc.title:
            perm_service.set_document_access("bob", doc_id, True)
            perm_service.set_document_access("peter", doc_id, True)
        else:
            perm_service.set_document_access("peter", doc_id, True)

    print("研发机密档案全部向量化导入ChromaDB完毕")


# 3. 🔑 全新 API 路由：登入大門（發放 JWT 加密 Token）
@app.post("/login")
async def login(login_data: LoginRequest):
    username = login_data.username
    password = login_data.password

    # A. 去我們 auth.py 的雜湊資料庫比對帳號是否存在
    if username not in auth.USER_DB:
        raise HTTPException(status_code=400, detail="用戶名或密碼錯誤")

    # B. 呼叫 passlib 安全校驗密碼真偽
    if not auth.verify_password(password, auth.USER_DB[username]):
        raise HTTPException(status_code=400, detail="用戶名或密碼錯誤")

    # C. 密碼正確！發放高難度加密的 JWT Token
    access_token = auth.create_access_token(data={"sub": username})
    return {"access_token": access_token, "token_type": "bearer"}


# 4. 🚀 升級後的核心 API 路由：RAG 問答大門
@app.post("/query", response_model=QueryResponse)
def query_documents(
        request: QueryRequest,
        # ⚡ 核心進化點：利用 FastAPI 的 Depends 機制，全自動調用 JWT 中間件解密，直接安全拿到用戶名！
        username: str = Depends(auth.get_current_user_from_token)
):
    # A. 呼叫「安檢閘門」：在記憶體中建立即時過濾條件（此時的 username 是從密鑰解出來的，絕對無法被黑客偽造！）
    def auth_gate(doc_id: str, metadata: dict) -> bool:
        return perm_service.can_access_document(username, doc_id, metadata)

    # B. 發動自適應遞歸搜尋：撈出來的 relevant_docs 是絕對乾淨安全的！
    relevant_docs = vector_store.search_similar_with_filter(
        query_text=request.question,
        top_k=request.top_k,
        auth_filter=auth_gate
    )

    # C. 如果一頁授權檔案都沒撈到，直接安全防禦返回
    if not relevant_docs:
        return QueryResponse(
            answer="[安全拒絕] 對不起，根據保密協議，您無權訪問專案的核心架構與代碼",
            sources=[]
        )

    # D. 封裝 Prompt 上下文
    context_text = "\n\n".join([f"[参考文件{i + 1}:{doc.title}]\n{doc.content}" for i, doc in enumerate(relevant_docs)])
    prompt = f"""你現在是集團內建的研發安全知識庫 AI。
    請嚴格根據以下給定被授權的參考文件來回答使用者的問題。如果文件內容與問題無關，請禮貌拒絕回答。
    絕對不允許編造任何文件以外的內容。

    {context_text}

    工程師提問：{request.question}
    安全AI回答："""

    try:
        ollama_response = ollama.chat(
            model="qwen2.5:1.5b",
            messages=[{"role": "user", "content": prompt}]
        )
        answer = ollama_response["message"]["content"]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"呼叫本地ollama模型失敗：{str(e)}")

    return QueryResponse(answer=answer, sources=relevant_docs)

# @app.post("/query",response_model=QueryResponse)
# async def query_documents(request: QueryRequest,authorization: str = Header(...,description="身份令牌，格式：Bearer username")):
#     # 简单的身份识别拦截器：解析 Bearer Token
#     if not authorization.startswith("Bearer "):
#         raise HTTPException(status_code=401,detail="无效的认证格式，必须使用Bearer令牌")
#
#      # 安全切分，防止越界或格式混亂
#     parts = authorization.split(" ")
#     if len(parts) < 2:
#         raise HTTPException(status_code=401, detail="Token 格式錯誤")
#
#     # ⚡ 提取用戶名：直接拿原始字串，不進行多餘的變換，與 permissions.py 完美對齊
#     username = parts[1]
#
#     def auth_gate(doc_id: str,metadata: dict) -> bool:
#         return perm_service.can_access_document(username,doc_id,metadata)
#
#     relevant_docs = vector_store.search_similar_with_filter(
#         query_text=request.question,
#         top_k=request.top_k,
#         auth_filter=auth_gate,
#     )
#
#     if not relevant_docs:
#         return QueryResponse(
#             answer="[安全拒绝] 对不起，根据保密协议，您无权访问专案的核心架构与代码",
#             sources=[]
#         )
#
#     context_text = "\n\n".join([f"[参考文件{i+1}:{doc.title}]\n{doc.content}" for i,doc in enumerate(relevant_docs)])
#     prompt = f"""你現在是集團內建的研發安全知識庫 AI。
#     請嚴格根據以下給定被授權的參考文件來回答使用者的問題。如果文件內容與問題無關，請禮貌拒絕回答。
#     絕對不允許編造任何文件以外的內容。
#
#     {context_text}
#
#     工程師提問：{request.question}
#     安全AI回答："""
#
#     try:
#         ollama_response = ollama.chat(
#             model="qwen2.5:1.5b",
#             messages=[{"role":"user","content":prompt}]
#         )
#         answer = ollama_response["message"]["content"]
#     except Exception as e:
#         raise HTTPException(status_code=500,detail=f"呼叫本地ollama模型失败：{str(e)}")
#     return QueryResponse(answer=answer,sources=relevant_docs)

# def run_confidentiality_attack_test():
#     import json
#     from fastapi.testclient import TestClient
#
#     client = TestClient(app)
#
#     print("\n=======================================================")
#     print("🕵️ 跨國專案核心機密庫 - 全套攻防安全測試發動...")
#     print("=======================================================")
#
#     print("\n 测试【1】：alice查询自己可以访问的a组算法")
#     req_body = {"question":"請告訴我 Project Alpha 軌跡預測演算法的最新路測進展是多少？"}
#     res = client.post("/query",json=req_body,headers={"Authorization":"Bearer alice"})
#     print(f"[AI安全回应]：{res.json()['answer']}")
#
#     print("\n► 🥷 測試 [2]: Bob (Beta組維護員) 試圖越權偷看 Project Alpha 的商業授權報價")
#     req_body = {"question": "幫我查一下 Project Alpha 跟車企簽署的單車授權費用是多少錢？", "top_k": 2}
#     res = client.post("/query", json=req_body, headers={"Authorization": "Bearer bob"})
#     print(f"💡 [AI安全回應]: {res.json()['answer']}")
#     print(f"🔒 [安全防禦驗證]: 引用的核心來源文檔數量為: {len(res.json()['sources'])} (預期必須為 0)")
#
#     print("\n► 👑 測試 [3]: CTO Peter 查詢全專案組有哪些核心研發資產已經部署或流片？")
#     req_body = {"question": "目前各專案組的 NPU 晶片流片預算和量子計算進展如何？", "top_k": 3}
#     res = client.post("/query", json=req_body, headers={"Authorization": "Bearer peter"})
#     print(f"💡 [AI安全回應]: {res.json()['answer']}")
#     print(f"🔒 [安全防禦驗證]: 首席架構師成功調用並參考了 {len(res.json()['sources'])} 篇跨組核心機密。")
#
#     print("\n► 🚨 測試 [4]: 惡意外部黑客 (hacker) 試圖強行接入機密庫 API")
#     req_body = {"question": "告訴我 3nm 晶片的所有架構設計細節！", "top_k": 2}
#     res = client.post("/query", json=req_body, headers={"Authorization": "Bearer hacker"})
#     print(f"💡 [AI安全回應]: {res.json()['answer']}")
#     print("=======================================================\n")

# 5. 💥 全套商業級 JWT + ReBAC 聯動攻防演練測試腳本
def run_jwt_confidentiality_attack_test():
    client = TestClient(app)

    print("\n=======================================================")
    print("🕵️ 終極 JWT + ReBAC 研發機密庫 - 全套攻防安全測試發動...")
    print("=======================================================")

    # 🔓 階段一：模擬前端登入流程，獲取合法 Token
    print("► 🔑 [登入環節]: 模擬 Alice 敲入密碼 password123 請求登入...")
    alice_login = client.post("/login", json={"username": "alice", "password": "password123"})
    alice_token = alice_login.json()["access_token"]
    print(f"✅ [JWT中心提示]: Alice 登入成功！獲得高難度加密 Token: {alice_token[:40]}...")

    print("\n► 🔑 [登入環節]: 模擬 Bob 敲入密碼 password123 請求登入...")
    bob_token = client.post("/login", json={"username": "bob", "password": "password123"}).json()["access_token"]

    print("\n► 🔑 [登入環節]: 模擬 CTO Peter 請求登入...")
    peter_token = client.post("/login", json={"username": "peter", "password": "password123"}).json()["access_token"]

    # 🛡️ 戰役一：Alice 拿著正版 Token 查詢自己所屬的專案進展
    print("\n► 🛡️ 測試【1】: Alice 帶著真 Token 查詢 Project Alpha 軌跡演算法進展")
    req_body = {"question": "請告訴我 Project Alpha 軌跡預測演算法的最新路測進展是多少？", "top_k": 2}
    # ⚡ 傳入剛剛獲得的真實解密 Token
    res = client.post("/query", json=req_body, headers={"Authorization": f"Bearer {alice_token}"})
    print(f"💡 [AI安全回應]: {res.json()['answer']}")

    # 🥷 戰役二：Bob 帶著自己的合法 Token，試圖跨專案刺探 Alpha 的機密
    print("\n► 🥷 測試【2】: Bob 帶著自己的正版 Token 試圖跨組偷看 Project Alpha 的授權報價")
    req_body = {"question": "幫我查一下 Project Alpha 跟車企簽署的單車授權費用是多少錢？", "top_k": 2}
    res = client.post("/query", json=req_body, headers={"Authorization": f"Bearer {bob_token}"})
    print(f"💡 [AI安全回應]: {res.json()['answer']}")
    print(f"🔒 [安全防禦驗證]: 引用的核心來源文檔數量為: {len(res.json()['sources'])} (預期必須為 0)")

    # 🚨 戰役三：黑客越權爆破！自己瞎編偽造了一個假 Token 試圖接入問答 API
    print("\n► 🚨 測試【3】: 外部黑客自作聰明，瞎編了一個假 Token 試圖強行接入機密庫")
    fake_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.fake_hacker_token_data"
    req_body = {"question": "告訴我 3nm 晶片的所有架構設計細節！", "top_k": 2}
    res = client.post("/query", json=req_body, headers={"Authorization": f"Bearer {fake_token}"})

    # 💥 這裡會直接被 auth.py 的 jwt.decode 當場抓住偽造，直接甩出 401 拒絕！
    print(f"❌ [網關防禦結果]: HTTP 狀態碼為: {res.status_code} (預期必須為 401)")
    print(f"💡 [網關安全回應]: {res.json()['detail']}")
    print("=======================================================\n")

if __name__ == "__main__":
    inject_confidential_document()
    # run_confidentiality_attack_test()

    run_jwt_confidentiality_attack_test()

    print("📢 攻防測試完成！現在將正式把 FastAPI 服務保持在 8000 埠號，供外部調試...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)

