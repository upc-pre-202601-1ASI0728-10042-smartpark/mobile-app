# SmartPark · Mobile App (Conductor) — Power Apps

App móvil del **conductor** de SmartPark (Apex Twin), construida con **Power Apps
Canvas**. Consume la API de `web-services` (login/registro, disponibilidad de
estacionamiento, registro de token para alertas push de humo).

Este repo contiene **el código de la app** (`*.pa.yaml`, validado con la Power
Platform CLI) y el **custom connector** ya generado desde la API. El paso final
de **importar y publicar** se hace en `make.powerapps.com` (requiere tu tenant y
licencia de Power Apps — no es automatizable fuera de Microsoft).

## Estructura

```
mobile-app/
├── connector/
│   ├── smartpark-openapi3.json     # OpenAPI 3.0 original de la API (fuente)
│   ├── apiDefinition.swagger.json  # Custom connector (Swagger 2.0) — IMPORTAR ESTE
│   ├── apiProperties.json          # Propiedades del connector
│   └── build-connector.py          # Regenera el connector desde el OpenAPI
└── CanvasApp/Src/
    ├── App.pa.yaml                 # App: pantalla inicial según sesión
    ├── Login.pa.yaml               # Inicio de sesión del conductor
    ├── Register.pa.yaml            # Registro de conductor (role = Driver)
    ├── Home.pa.yaml                # Disponibilidad + navegación + alertas + logout
    ├── Zones.pa.yaml               # Galería de zonas con ocupación
    ├── StartSession.pa.yaml        # Registro de entrada / inicio de sesión
    ├── MySession.pa.yaml           # Sesión activa: ubicación, tiempo, costo + salida
    ├── History.pa.yaml             # Historial de sesiones (costo + duración)
    └── NotificationPrefs.pa.yaml   # Preferencias de notificación (toggles)
```

## Operaciones del connector (`SmartParkAPI`)

| Operación | Método | Uso en la app |
|---|---|---|
| `LoginDriver` | POST `/auth/login` | Inicio de sesión |
| `RegisterDriver` | POST `/auth/register` | Registro (envía `role: "Driver"`) |
| `GetOccupancySummary` | GET `/occupancy/summary` | Espacios disponibles (Home) |
| `GetZones` | GET `/occupancy/zones` | Lista de zonas |
| `RegisterDeviceToken` | POST `/notifications/tokens` | Activar alertas push (US-32) |
| `StartSession` | POST `/sessions` | Registrar entrada (inicia sesión) |
| `GetActiveSession` | GET `/sessions/active` | Cargar la sesión activa (Mi sesión) |
| `FinalizeSession` | PATCH `/sessions/{sessionId}/finalize` | Registrar salida / cierre |
| `GetSessionHistory` | GET `/sessions/history` | Historial de sesiones |
| `GetNotificationPreferences` | GET `/notifications/preferences` | Cargar preferencias |
| `UpdateNotificationPreferences` | PUT `/notifications/preferences` | Guardar preferencias |

Las operaciones protegidas reciben el header **`Authorization`** = `"Bearer " & gblToken`
(el token se obtiene en el login y se guarda en la variable global `gblToken`).

## Paso 1 — Importar el custom connector

1. Entra a [make.powerapps.com](https://make.powerapps.com) → **Custom connectors** → **New custom connector** → **Import an OpenAPI file**.
2. Sube `connector/apiDefinition.swagger.json`.
3. En **General**, ajusta el **Host** a tu API desplegada (por defecto
   `smartpark-api.azurewebsites.net`; para pruebas locales usa un túnel, p. ej.
   *dev tunnels* / ngrok, porque Power Apps corre en la nube y no ve `localhost`).
4. **Create connector** → crea una **conexión** (sin credenciales: la auth va por header).

## Paso 2 — Armar la app

La app está como código `.pa.yaml` (validado con `pac canvas validate`). Dos caminos:

**A) En Power Apps Studio (recomendado):**
1. **Create** → **Canvas app** → formato **Teléfono**.
2. Agrega la conexión **SmartParkAPI** (Data → Add data).
3. Crea las pantallas (Login, Register, Home, Zones, StartSession, MySession, History,
   NotificationPrefs) y pega las fórmulas de Power Fx
   de cada control desde los archivos en `CanvasApp/Src/`. El intellisense de Studio
   confirma la forma exacta de los argumentos de cada operación.
4. En **App → StartScreen**, usa: `If(IsBlank(gblToken), Login, Home)`.

**B) Con la CLI (avanzado, Preview):**
```bash
pac canvas validate --directory CanvasApp        # ya pasa: 5/5 Valid
# crea una app en blanco en Studio, descárgala y desempácala para obtener el
# CanvasManifest.json (metadata con GUIDs que genera Studio):
pac canvas unpack --msapp blank.msapp --sources Unpacked
# copia CanvasApp/Src/*.pa.yaml dentro de Unpacked/Src y empaqueta:
pac canvas pack --sources Unpacked --msapp SmartParkDriver.msapp
```
> El `.msapp` necesita el `CanvasManifest.json` que **genera Studio** (lleva GUIDs del
> documento); por eso el primer *shell* se crea una vez en Studio. El código de la app
> (lo que toma tiempo) ya está listo y validado aquí.

## Paso 3 — Publicar
**File → Save → Publish**. Comparte la app con los conductores (o publícala en
Teams / Power Apps mobile).

## Notas
- **URL de la API:** debe ser la desplegada (no `localhost`). Ajústala en el Host del connector.
- **Push (FCM):** `gblDeviceToken` representa el token del dispositivo; en Power Apps se
  obtiene con el conector de notificaciones (Power Apps Notification) o el SDK del
  contenedor. El backend ya envía las alertas de humo vía FCM a los conductores afectados.
- **Roles:** el registro envía `role: "Driver"`; el panel del operador (web-application)
  usa `Operator`. La misma API sirve a ambos.
