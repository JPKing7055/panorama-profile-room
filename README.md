# panorama-profile-room

360° 全景個人介紹房間：環顧房間、點擊物件認識我，書桌旁的角色會用我的聲音回答問題。

A 360° panoramic room that introduces me — look around, tap objects, and chat with my avatar in my own voice.

線上版：https://jpking7055.github.io/panorama-profile-room/

## 玩法

- 拖曳畫面環顧房間（滑鼠滾輪可縮放）
- 點發光的物件：每個物件介紹一個主題
- 點標著「門」的熱點：走到另一個房間（書房 ↔ 興趣房）
- 點書桌旁的角色：用我的聲音回答常見問題，嘴型與字幕同步

## 檔案結構

| 檔案 | 用途 |
| --- | --- |
| `index.html` | 全景檢視（WebGL，不依賴外部函式庫）、熱點、面板、角色、音效 |
| `room.json` | 房間設定：每個房間（scene）的全景圖、起始視角、角色位置、熱點的位置與內容 |
| `faq.json` | 角色問答的題目、答案與語音（與 AR 名片共用格式） |
| `assets/study.jpg`、`assets/hobby.jpg` | 書房與興趣房的 360 度全景圖（equirectangular，4096×2048） |
| `assets/avatar/` | 角色的四種姿勢圖 |
| `audio/` | 答案語音與嘴型用的音量曲線 |
| `tools/make_placeholder.py` | 產生暫代用的方盒房間全景圖 |

## 修改內容

- **改文字**：編輯 `room.json` 的 `title`、`lead`、`items`、`links`。
- **換全景圖**：取代 `assets/` 裡對應房間的圖，縮放成 4096×2048（寬高需為 2 的次方）。
  - 真正的 360 度全景圖：左右邊緣要能無縫相接。
  - 廣角單張圖（看不到背後）：在該房間加上 `"wide": {"hfov": 170, "aspect": 原圖高÷寬}`，會以半景方式顯示，左右轉動有範圍限制。
- **加一扇門**：熱點加上 `"goto": "房間 id"`，點了就會走進那個房間。
- **直接進某個房間**：網址加上 `?room=hobby`。
- **調整熱點位置**：網址加上 `?yaw=角度&pitch=角度` 可以直接看某個方向，找到物件的角度後填回 `room.json`。
  - `yaw`：水平角度，0 是起始正前方附近，往右為正（-180 到 180）
  - `pitch`：垂直角度，往上為正

## 相關專案

- [AR 互動名片](https://github.com/JPKing7055/ar-business-card)：同一個角色、同一套語音與問答
