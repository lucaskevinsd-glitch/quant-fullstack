# Deploy quant-fullstack to Render (24/7)

## One-time setup

1. Open https://dashboard.render.com and sign in with GitHub  
2. **New +** → **Blueprint**  
   - or **Web Service** → connect `lucaskevinsd-glitch/quant-fullstack`  
3. Use settings from `render.yaml`:
   - Runtime: Python  
   - Build: `pip install -r requirements.txt && pip install -e .`  
   - Start: `python -m quant_fullstack serve --host 0.0.0.0 --port $PORT`  
   - Health: `/api/health`  
4. Create service → wait until status is **Live**  
5. Copy URL, e.g. `https://quant-fullstack-xxxx.onrender.com`

## Point the stock site to it

On any browser console for https://stocks.lucaskevin.eu.cc :

```js
localStorage.setItem('sng_quant_api', 'https://YOUR-SERVICE.onrender.com')
location.reload()
```

Or edit `stock-news-glance/config.js` `quantApiBase` and redeploy the site.

## Free plan notes

- Spins down after idle; first request may take 30–60s  
- Health check wakes it  
- Not for HFT; fine for research API  
