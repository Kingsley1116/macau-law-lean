# 澳門法例研究 · Cloudflare Workers

這是已建置的公開網站。Worker 名稱為 `macau-law-lean`。解壓後保留隱藏的 `.cloudflare/output/v1/` 目錄，在此檔案所在的資料夾執行命令。

## 先驗證

使用 Node.js 24.24.0 和 npm。已安裝較舊版本時，可先執行 `npm exec --yes --package=node@24.24.0 -- sh` 開啟臨時環境。以下命令只做模擬部署。

```sh
npx --yes cf@1.1.0 deploy --prebuilt --dry-run
```

## 正式發佈

確認帳戶及 Worker 名稱後才執行下列命令。正式部署會取代同名服務的現行版本，已登入時可略過第一行。

```sh
npx --yes cf@1.1.0 auth login
npx --yes cf@1.1.0 deploy --prebuilt
```

發佈後在服務根目錄開啟 `/`、`/pt/`、`/findings/`、`/basic-law/` 及 `/sitemap.xml`。僅需隨包提供的靜態資源與 Worker。修改內容或服務名稱後，請從完整的 Git 專案重新建置。

## Português

Extraia o pacote sem remover a pasta oculta `.cloudflare/output/v1/`. Abra um terminal na pasta deste ficheiro com Node.js 24.24.0 e npm. O primeiro bloco de comandos simula a publicação. O segundo inicia a sessão e publica o Worker `macau-law-lean` na conta escolhida, substituindo a versão anterior se existir. A página em português fica em `/pt/`.
