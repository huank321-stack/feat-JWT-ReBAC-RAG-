# ReBAC + JWT Powered Secure RAG System (Python Version)

🎨 **科技大廠跨國專案核心機密庫 - 雙重複合防禦型 RAG 完全體架構**

本專案是用 Python 100% 完美逆向重構大廠級**權限感知自適應 RAG（檢索增增強生成）**的商用骨架。
專案核心旨在解決多用戶 RAG 環境下，傳統提示詞優化（Prompt Engineering）無法防禦越權刺探與提示詞注入（Prompt Injection）的隱私洩密痛點。

---

## 🛡️ 雙重複合防禦審美 (Dual-Layer Defense Architecture)

本專案嚴格貫徹「不信任大模型自身防線」的**防禦性編程（Defensive Programming）**意識，在數據接觸到大模型大腦之前，將敏感數據在記憶體中物理抹除：

1. **第一道防線：JWT 無狀態安全網關 (API Gateway)**
   - 拒絕明文身份傳參。利用 FastAPI 的 `Depends` 依賴注入與 `PyJWT` 加密。
   - 用戶登入成功後，由後端最高機密 `SECRET_KEY` 發放高難度加密的數字護照。黑客在最外層惡意爆破偽造 Token 時，會在 **0.001 秒內被網關當場轟殺（返回 401 Unauthorized）**，零消耗 LLM Token 資源。
2. **第二道防線：ReBAC 基於關係的訪問控制 (Relation-Based Access Control)**
   - 複現 Google Zanzibar 論文安全審美，捨棄傳統 RBAC 臃腫的權限表。
   - 文件 ID（鎖頭）與用戶/專案組（鑰匙）在寫入時動態綁定。在向量檢索的當下，未授權的文件直接從記憶體候選池中物理閹割。

---

## 🔄 核心秘密武器：自適應遞歸翻倍搜尋算法

### 🚨 傳統多租戶 RAG 的「降智痛點」
> 假設大模型需要參考 3 篇文檔才能給出高質量的回答（Top-K = 3）。傳統資料庫查出前 3 篇最相關文檔，但其中 2 篇因為權限被安全引擎無情過濾。
> 最終塞給大模型的只剩 1 篇文檔。**LLM 因為缺乏足夠的上下文信息，回答直接「降智」、殘缺不全。**

### 💡 本專案的破局算法：`Multiplier * 2` 自動自我迭代
本專案在 `storage.py` 中實現了極具機械美感的非同步自適應遞歸算法：
1. 初始檢索時，故意擴大極限，讓 `Limit = TopK * Multiplier(2)`。
2. 經過 `_apply_filter` 權限安全閘門無情過濾。
3. 評判剩下的安全文件數量：
   - **如果夠吃**：裁剪至精確數量，安全通關。
   - **如果被濾掉太多，不夠 LLM 吃**：發動自動大招！將乘數翻倍（`Multiplier = Multiplier * 2`），以 **2 -> 4 -> 8 -> 16** 的幾何級數重新重查資料庫擴大候選池，動態補救！
   - **熔斷保護**：內置 `MaxAttempts(10)` 安全牆，防止因資料庫榨乾而陷入無盡死循環，確保高併發下的系統健壯性。

---

## 🗂️ 專案模組職責分層 (Project Structure)

專案嚴格遵循大廠「高內聚、低耦合」的分層美學，各組件隨插即用，主體結構穩如泰山：
```text
python_version/
├── data/                  # ⚡ 擴充功能：ChromaDB 永久儲存的物理落盤硬碟檔案
├── main.py                # 📡 傳達室： FastAP I路由閘門、資料灌入、內建全套攻防腳本
├── models.py              # 📐 設計圖：Pydantic 數據形狀校驗規格
├── auth.py                # 🔐 網關：JWT 加密、SHA256 密碼雜湊校驗
├── storage.py             # 🔍 心臟：ChromaDB 封裝與自適應遞歸翻倍搜尋算法
└── permissions.py         # 🛂 門衛：大廠專案組圖關係模擬安檢中心
```

---

## 🎬 內建全套跨國專案自動化安全攻防腳本

系統內建注入了四份大廠極高等級的「跨國研發機密資產」：
* 📜 **Project Alpha** ── 自動駕駛核心軌跡預測演算法 (授權：Alice, Peter)
* 📜 **Project Alpha** ── 商業落地與供應鏈定價保密協議 (授權：Alice, Peter)
* 📜 **Project Beta** ── 下一代 3nm 晶片製程架構設計圖 (授權：Bob, Peter)
* 📜 **Project Gamma** ── 量子計算編譯器底層原始碼 (授權：Peter)

專案啟動時，會自動在記憶體中發動**四場精彩的商業間諜攻防戰**，你將會在終端機親眼目睹以下高光日誌：
- **【攻防一：Alice 正常查詢】** ➔ JWT 解密成功，OpenFGA/Mock 判定有權限，LLM（`qwen2.5:1.5b`）吃下被授權 Context，流暢用純中文輸出自動駕駛算法進展。
- **【攻防二：Bob 越權刺探 ── 核心防禦奇蹟】** ➔ Bob 試圖跨組偷查 Alpha 專案單車 \$1,200 美元的商務協議。RAG 管道在記憶體中將 Alpha 文件物理蒸發，**自適應翻倍日誌瘋狂彈出**，補救重查後有效文檔依然為 0。大模型大腦一片空白，吐出法務級別的無懈可擊回應：「我找不到任何關於 Alpha 的費用信息」，**刺探攻擊徹底失敗！**
- **【攻防三：CTO Peter 全局審計】** ➔ Peter 帶有萬用字元（`project:*`）最高權限，AI 同時合併參考多個專案的機密，吐出具備極高商業水準的跨專案巨集觀審計報告。
- **【攻防四：黑客偽造 Token 惡意爆破】** ➔ 外部黑客瞎編了一串假 Token 試圖強行接入 API。**連向量資料庫和 LLM 都還沒碰到，最外層的 JWT 引擎在 0.001 秒內當場將黑客轟殺，返回 401 Unauthorized**。

---

## 🚀 快速開始 (Quick Start)

### 1. 建立 Python 3.11 虛擬環境並配置國內加速源
```bash
conda create -n rerag-python python=3.11 -y
conda activate rerag-python

# 配置清華大學加速源
conda config --add channels https://pypi.tuna.tsinghua.edu.cn/simple
conda config --set show_channel_urls yes
```

### 2. 安裝核心依賴套件
```bash
pip install fastapi uvicorn ollama chromadb pyjwt passlib[bcrypt] -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3. 啟動本地大模型容器 (Docker Desktop)
確保本地拉取了 `qwen2.5:1.5b`（或 `llama3.2:1b`）以及 `nomic-embed-text`，隨後啟動容器：
```bash
docker start rerag-ollama
```

### 4. 榮譽開跑，見證全套安全攻防日誌
```bash
cd ~/rerag-rebac/python-version
python main.py
```

---

## 📈 未來進階路徑 (Production Roadmap)
- [x] **物理磁碟持久化**：ChromaDB 使用 `PersistentClient` 物理落盤。
- [x] **商業級去重更新**：重構資料存儲為 `.upsert()`，實現開機唯一鍵去重校驗。
- [x] **JWT 網關硬核接入**：實現前後端分離的無狀態數字護照防禦。
- [ ] **分佈式圖關係對接**：計畫未來全面接入微軟/CNCF 的 **OpenFGA** 圖數據庫，實現跨地域百萬級圖遍歷（DFS）校驗。
