# 第 11 章：Jack 語言編譯器（Jack Compiler）

## 1. 編譯器程式
- [jack_compiler.py](./jack_compiler.py)（完整實作 Jack 詞法分析器 Tokenizer、符號表 SymbolTable、語法分析與程式碼生成 CompilationEngine 及 VMWriter，將 `.jack` 編譯為 `.vm`）

## 2. 執行方式與編譯結果

```powershell
py 11\jack_compiler.py
```

### 執行輸出紀錄
```text
（跑完 py 11\jack_compiler.py 後，把終端機印出的「已成功編譯: ...」全部貼在這裡）
```

## 3. 測試專案列表

| 測試專案 | 說明 | 驗證方式 |
| :--- | :--- | :--- |
| Seven | 基礎算術運算與 `Output.printInt` | VMEmulator 螢幕印出 `7` |
| ConvertToBin | 迴圈、條件判斷與二進位轉換 | VMEmulator 驗證 RAM 輸出結果 |
| Square | 物件導向、建構子、方法呼叫與鍵盤控制 | VMEmulator 可用方向鍵移動與縮放正方形 |
| Average | 陣列配置、字串處理與鍵盤輸入 | VMEmulator 輸入數列後正確印出平均值 |
| Pong | 完整多類別大型遊戲專案 | VMEmulator 可正常進行 Pong 遊戲 |
| ComplexArrays | 巢狀陣列索引與複雜運算式求值 | VMEmulator 螢幕印出正確測試結果 |

## 4. 聲明

本作業之 `jack_compiler.py` 程式碼與說明文件係透過 AI 協作輔助完成，並於本地環境實際執行編譯產生所有 `.vm` 檔案，且透過 Virtual Machine Emulator 驗證通過。