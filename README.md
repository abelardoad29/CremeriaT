# Quesería Offline (Flet + SQLite)

Aplicación 100% offline para captura de ventas, producción, gastos y proveedores de leche.

## Requisitos
- Python 3.14+
- Windows

## Instalación
```powershell
py -m pip install flet openpyxl
```

## Ejecutar
```powershell
python app.py
```

La base de datos local se guarda en `queseria.db` en el mismo folder.

## Backups
En **Configuración** usa el botón **Respaldar DB**. Se crea una copia con timestamp en `backups/`.

## Exportar a Excel
- Ventas diarias: desde **Ventas** con “Exportar Excel”.
- Exportación por rango: desde **Dashboard** o **Configuración**.

## Notas
- Modo captura `live` o `manual` guarda en `store_sales` con `capture_mode` y `source_note`.
- “Fiado” queda con `is_credit=1` y `credit_status='open'`.
- Producción de “Panela” se registra en piezas y `avg_piece_weight` (kg/pza).
