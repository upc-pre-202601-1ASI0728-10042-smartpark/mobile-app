# -*- coding: utf-8 -*-
"""Convierte el OpenAPI 3.0 de la API en un Swagger 2.0 para un custom connector
de Power Apps. Las operaciones protegidas exponen el header 'Authorization' de
forma explicita (el conductor pasa 'Bearer <jwt>' tras el login)."""
import json

src = json.load(open('smartpark-openapi3.json', encoding='utf-8'))


def fixrefs(o):
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if k == '$ref' and isinstance(v, str):
                out[k] = v.replace('#/components/schemas/', '#/definitions/')
            else:
                out[k] = fixrefs(v)
        return out
    if isinstance(o, list):
        return [fixrefs(i) for i in o]
    return o


out = {
    "swagger": "2.0",
    "info": {
        "title": "SmartPark API",
        "description": "API de SmartPark para la app del conductor (Power Apps).",
        "version": "v1",
    },
    "host": "smartpark-api.azurewebsites.net",
    "basePath": "/api/v1",
    "schemes": ["https"],
    "consumes": ["application/json"],
    "produces": ["application/json"],
    "paths": {},
    "definitions": fixrefs(src.get('components', {}).get('schemas', {})),
}

AUTH_FREE = {("/auth/login", "post"), ("/auth/register", "post")}

OPID = {
    ("/auth/register", "post"): "RegisterDriver",
    ("/auth/login", "post"): "LoginDriver",
    ("/notifications/tokens", "post"): "RegisterDeviceToken",
    ("/occupancy/summary", "get"): "GetOccupancySummary",
    ("/occupancy/zones", "get"): "GetZones",
    ("/occupancy/zones/{zoneId}/spaces", "get"): "GetZoneSpaces",
    ("/alerts/smoke", "get"): "GetSmokeAlerts",
    ("/alerts/smoke", "post"): "IngestSmokeAlert",
}

for path, ops in src['paths'].items():
    p = path.replace('/api/v1', '')
    out['paths'].setdefault(p, {})
    for m, op in ops.items():
        new = {
            "operationId": OPID.get((p, m)) or op.get('operationId') or (m + p.replace('/', '_')),
            "summary": OPID.get((p, m)) or op.get('summary', ''),
            "description": op.get('description', ''),
            "parameters": [],
            "responses": {},
        }
        for prm in op.get('parameters', []):
            sch = prm.get('schema', {})
            new['parameters'].append({
                "name": prm['name'],
                "in": prm['in'],
                "required": prm.get('required', prm['in'] == 'path'),
                "type": sch.get('type', 'string'),
            })
        rb = op.get('requestBody')
        if rb:
            sch = rb.get('content', {}).get('application/json', {}).get('schema')
            if sch:
                new['parameters'].append({"name": "body", "in": "body", "required": True, "schema": fixrefs(sch)})
        if (p, m) not in AUTH_FREE:
            new['parameters'].append({
                "name": "Authorization", "in": "header", "required": True, "type": "string",
                "description": "Bearer <token JWT del conductor>",
            })
        for code, resp in op.get('responses', {}).items():
            r = {"description": resp.get('description', '')}
            sch = resp.get('content', {}).get('application/json', {}).get('schema')
            if sch:
                r['schema'] = fixrefs(sch)
            new['responses'][code] = r
        if not new['responses']:
            new['responses']['200'] = {"description": "OK"}
        out['paths'][p][m] = new

json.dump(out, open('apiDefinition.swagger.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
print("OK:", len(out['paths']), "paths,", sum(len(v) for v in out['paths'].values()), "ops,", len(out['definitions']), "definitions")
