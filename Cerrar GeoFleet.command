#!/bin/bash
pkill -f "uvicorn app.main:app" 2>/dev/null || true
echo "GeoFleet se cerro correctamente."
sleep 1
