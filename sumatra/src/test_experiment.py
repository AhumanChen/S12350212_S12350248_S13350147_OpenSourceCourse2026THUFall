import json
import os

# 讀取實驗參數
with open("params/test_params.json", "r", encoding="utf-8") as f:
    params = json.load(f)

# 取得參數
a = params["a"]
b = params["b"]
iterations = params["iterations"]

# 執行簡單運算
result = 0

for i in range(iterations):
    result += a * i + b

# 建立輸出資料夾
os.makedirs("Data", exist_ok=True)

# 儲存實驗結果
output = {
    "a": a,
    "b": b,
    "iterations": iterations,
    "result": result
}

with open("Data/result.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=4)

print("實驗執行完成！")
print("實驗參數：", params)
print("計算結果：", result)
