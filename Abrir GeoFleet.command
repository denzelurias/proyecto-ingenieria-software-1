#!/bin/bash
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  python3 scripts/launch_geofleet.py
else
  echo "No se encontro Python 3. Pide apoyo tecnico para instalar Python."
  read -n 1 -s -r -p "Presiona cualquier tecla para cerrar"
fi

