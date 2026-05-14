# Caravel User Project Precheck ワークフロー

## 基本方針

**ローカルLVSは実行しない。** 70万トランジスタ規模のデザインではローカルLVSが15時間以上かかって終わらない。代わりにChipFoundryのリモートサーバーでprecheckを実行する。

---

## セットアップ（初回のみ）

### 1. ChipFoundryにログイン
```bash
cf login
```

### 2. プロジェクト初期化
```bash
cf init
# GitHub repo URLを自分のリポジトリに設定（例: vermiscore/caravel_user_project）
```

### 3. GitHub Appのインストール
- プラットフォームページ → Remote precheck → "Open GitHub to install the app"
- `Only select repositories` を選んで自分のリポジトリだけ許可

### 4. GitHubリポジトリの準備
```bash
# 大きいファイルをgitignoreに追加
echo "verilog/gl/user_project_wrapper.v" >> .gitignore
echo ".github/workflows/" >> .gitignore

git remote set-url origin https://github.com/YOUR_USERNAME/caravel_user_project.git
```

---

## ハードニングフロー

### Step 1: マクロ（ucb_top等）のharden
```bash
cf harden <macro_name>
```
- LVS ✅ DRC ✅ を確認
- 自動的に `gds/`, `lef/`, `verilog/gl/`, `spef/`, `lib/` に保存される

### Step 2: config.jsonの設定（user_project_wrapper）

重要な設定項目：
```json
{
    "EXTRA_VERILOG_MODELS": ["dir::../../verilog/gl/<macro>.v"],
    "SYNTH_ELABORATE_ONLY": true,
    "ERROR_ON_NL_ASSIGN_STATEMENTS": false,
    "ERROR_ON_UNMAPPED_CELLS": false,
    "MACROS": {
        "<macro_name>": {
            "gds": ["dir::../../gds/<macro>.gds"],
            "lef": ["dir::../../lef/<macro>.lef"],
            "instances": {
                "mprj": {"location": [175, 15], "orientation": "N"}
            },
            "nl": ["dir::../../verilog/gl/<macro>.v"],
            "spef": {
                "min_*": ["dir::../../spef/multicorner/<macro>.min.spef"],
                "nom_*": ["dir::../../spef/multicorner/<macro>.nom.spef"],
                "max_*": ["dir::../../spef/multicorner/<macro>.max.spef"]
            },
            "lib": {"*": "dir::../../lib/<macro>.lib"}
        }
    },
    "PDN_MACRO_CONNECTIONS": ["mprj VPWR VGND vccd1 vssd1"]
}
```

**注意：** マクロの電源ピン名がVPWR/VGNDかvccd1/vssd1かをLEFで確認する
```bash
grep -A3 "PIN VPWR" lef/<macro>.lef
```

### Step 3: wrapperのharden
```bash
cf harden user_project_wrapper
```

### Step 4: GDSをコピー
```bash
cp openlane/user_project_wrapper/runs/<latest>/49-magic-streamout/user_project_wrapper.gds gds/user_project_wrapper.gds
```

---

## PDN接続のトラブルシューティング

マクロのVPWRピンをwrapperのPDNストライプに合わせる：

```python
# wrapperのPDNストライプ位置（デフォルト設定の場合）
stripes = [5 + 180*i for i in range(20)]
# [5, 185, 365, 545, ...]

# マクロのVPWRピン位置をLEFから確認
# lef/<macro>.lef の "PIN VPWR" → "RECT x1 y1 x2 y2"

# マクロ配置位置の計算
# macro_x = stripe_x - vpwr_pin_x
# 例: 185 - 9.72 = 175.28 → config.jsonで "location": [175, 15]
```

---

## GPIO設定

```bash
cf gpio-config
# TUIで設定してdで保存
# 自動的にverilog/rtl/user_defines.vが更新される
```

---

## Precheck実行

### ローカル（LVS以外）
```bash
cf precheck --skip-checks lvs
```

### リモート（LVS含む全チェック）← 推奨
```bash
# 変更をcommit & push
git add gds/user_project_wrapper.gds verilog/gl/<macro>.v lef/<macro>.lef
git add verilog/rtl/user_defines.v .cf/project.json
git commit -m "Update design files"
git push

# リモートprecheck実行（約30分）
cf precheck --remote --poll --wait-timeout 0
```

### 個別チェック
```bash
cf precheck --checks xor
cf precheck --checks lvs
cf precheck --checks oeb
```

---

## よくあるエラーと対処

| エラー | 原因 | 対処 |
|--------|------|------|
| `VERILOG_FILES_BLACKBOX` deprecated | LibreLane 2.4+ | `EXTRA_VERILOG_MODELS`に変更 |
| `No macro instance mprj found` | MACROS設定のkey名が違う | `ucb_top`などを`mprj`に変更 |
| `ERROR_ON_NL_ASSIGN_STATEMENTS` | assign文がnetlistに残る | `false`に設定 |
| LVS: Unmatched Pins | 電源ピン未接続 | PDN_MACRO_CONNECTIONSとマクロ配置位置を調整 |
| OEB FAIL: missing bias VPWR | VPWRがPDNに接続されていない | マクロ配置位置をPDNストライプに合わせる |
| GPIO Defines FAIL (remote) | 公式テンプレートリポジトリを参照 | `cf init`で自分のリポジトリURLに変更 |
| Local LVS timeout | デザインが大きすぎる | `--skip-checks lvs`でスキップしremoteで実行 |

---

## lvs_config.jsonの設定

`lvs/user_project_wrapper/lvs_config.json`のVerilogファイルをマクロに合わせて更新：

```json
{
    "LVS_VERILOG_FILES": [
        "$UPRJ_ROOT/verilog/gl/<macro>.v",
        "$UPRJ_ROOT/verilog/gl/$TOP_SOURCE.v"
    ]
}
```

---

## チェックリスト（提出前）

- [ ] `cf gpio-config` 実行済み
- [ ] `cf harden <macro>` LVS/DRC PASS
- [ ] `cf harden user_project_wrapper` 完了
- [ ] `cf precheck --skip-checks lvs` 全PASS
- [ ] `cf precheck --remote --poll` LVS PASS
- [ ] OEB PASS
- [ ] GPIO Defines PASS
