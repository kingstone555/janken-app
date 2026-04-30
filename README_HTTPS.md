HTTPS ローカル実行手順

概要
- 開発マシンで HTTPS（自己署名証明書）を使って `uvicorn` 経由でアプリを立ち上げるための手順です。
- `cert.pem` と `key.pem` をプロジェクトルート（この `README_HTTPS.md` があるフォルダ）に置き、`run_https.bat` を実行します。
- ブラウザで `https://127.0.0.1:8000/ui` にアクセスします（自己署名証明書のため警告が出ます）。

1) OpenSSL を使って自己署名証明書を作る（推奨）

Windows に OpenSSL がある場合（Git の OpenSSL など）、以下を PowerShell / CMD で実行してください。

```powershell
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout key.pem -out cert.pem -subj "/CN=localhost"
```

これで `cert.pem`（証明書）と `key.pem`（秘密鍵）が作成されます。

2) OpenSSL が無い場合（PowerShell の手順）

Windows の PowerShell で自己署名証明書を作り、PFX → PEM に変換する手順（OpenSSL が必要）:

```powershell
# PowerShell: 証明書を作成して PFX にエクスポート
$cert = New-SelfSignedCertificate -DnsName "localhost" -CertStoreLocation "Cert:\LocalMachine\My" -NotAfter (Get-Date).AddYears(1)
$pwd = ConvertTo-SecureString -String "temp-pass" -Force -AsPlainText
Export-PfxCertificate -Cert $cert -FilePath .\temp_cert.pfx -Password $pwd

# ここから OpenSSL が必要（pfx -> pem）
openssl pkcs12 -in temp_cert.pfx -nocerts -out key.pem -nodes -password pass:temp-pass
openssl pkcs12 -in temp_cert.pfx -clcerts -nokeys -out cert.pem -password pass:temp-pass
del temp_cert.pfx
```

注意: 上の PowerShell-only で PEM を直接作る簡便な単一コマンドは環境によって安定しないため、OpenSSL が使えることを前提にしています。

3) 起動

プロジェクトルートに `cert.pem` と `key.pem` を置いたら、PowerShell で次を実行:

```powershell
.\run_https.bat
```

あるいは直接 uvicorn を実行:

```powershell
c:\path\to\venv\Scripts\python.exe -m uvicorn main:app --reload --app-dir "c:\path\to\project\venv" --ssl-keyfile key.pem --ssl-certfile cert.pem
```

4) 動作確認

- ブラウザで `https://127.0.0.1:8000/ui` を開く。
- 自己署名証明書なので警告が出ます。ローカル専用の開発用途であれば「詳細→続行」等で進めてください。

5) 注意点

- 本番環境では正規の CA 発行証明書（Let’s Encrypt 等）を使用してください。
- ブラウザのセキュリティ警告を回避したい場合は `mkcert` 等でローカル CA を作成して信頼する方法を検討してください。
