# RouteBD — Open-Source Bangladesh Transit & Fare Directory

An open-source, zero-signup web application for discovering **Bus**, **Minibus (Leguna)**, and **Metrorail (MRT Line-6)** routes, estimated fares, commuter guidance, interactive OpenStreetMap mini route maps, and emergency contacts across Dhaka and Bangladesh.

## Features
- **No Sign-Up Required:** Open directly in any desktop or mobile browser.
- **3 Transit Modes:** Bus, Minibus (Leguna), and Dhaka Metrorail (all 16 stations from Uttara North to Motijheel with automatic fare calculation).
- **Interactive Route Maps:** Auto-generates road geometries using OpenStreetMap (Nominatim + OSRM) and renders interactive Leaflet maps.
- **Community Route & City Expansion:** Anyone can add new routes, stops, or cities (Dhaka, Chittagong, Rajshahi, Sylhet, Khulna, Narayanganj, Jamalpur, etc.).
- **One-Tap Emergency Directory:** Direct numbers for National Emergency (`999`), Women & Children Helpline (`109`), DMP Police Stations, RAB Battalions, and Highway Police.

## Deploy to Vercel
1. Extract this ZIP and push the files to a GitHub repository.
2. Import the repository into [Vercel](https://vercel.com).
3. Keep the **Root Directory** set to `./` and click **Deploy**. Vercel automatically detects `main.py` (FastAPI) and serves `public/index.html`.
