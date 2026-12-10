import uuid
from flask import Blueprint, jsonify, request
from app.db import db

locais_bp = Blueprint("locais", __name__)


def vincular_localizacao(no_label, no_id, relacao, dados_local):
    """Cria ou reutiliza um nó :Location e cria o relacionamento com Post, Event ou Community."""
    if not isinstance(dados_local, dict):
        return

    nome = (dados_local.get("nome") or "").strip()
    if not nome:
        return

    cidade = (dados_local.get("cidade") or "").strip()
    estado = (dados_local.get("estado") or "").strip()

    lat_raw = dados_local.get("latitude")
    lon_raw = dados_local.get("longitude")
    lat = float(lat_raw) if lat_raw not in (None, "") else None
    lon = float(lon_raw) if lon_raw not in (None, "") else None

    if lat is not None and lon is not None:
        chave_unica = f"{nome.lower()}|{round(lat, 3)}|{round(lon, 3)}"
    else:
        chave_unica = f"{nome.lower()}|{cidade.lower()}|{estado.lower()}"

    db.query(f"""
        MATCH (n:{no_label} {{id: $no_id}})
        MERGE (l:Location {{chave_unica: $chave_unica}})
        ON CREATE SET l.id = $location_id,
                      l.nome = $nome,
                      l.cidade = $cidade,
                      l.estado = $estado,
                      l.latitude = $lat,
                      l.longitude = $lon,
                      l.coordenadas = CASE
                          WHEN $lat IS NOT NULL AND $lon IS NOT NULL
                          THEN point({{latitude: $lat, longitude: $lon}})
                          ELSE null
                      END,
                      l.data_criacao = datetime()
        MERGE (n)-[:{relacao} {{data_hora: datetime()}}]->(l)
    """, {
        "no_id": no_id,
        "chave_unica": chave_unica,
        "location_id": str(uuid.uuid4()),
        "nome": nome,
        "cidade": cidade,
        "estado": estado,
        "lat": lat,
        "lon": lon,
    })


@locais_bp.route("/sugerir", methods=["GET"])
def sugerir_locais():
    q = (request.args.get("q") or "").strip()
    lat_raw = request.args.get("lat")
    lon_raw = request.args.get("lon")

    if lat_raw and lon_raw:
        try:
            lat = float(lat_raw)
            lon = float(lon_raw)
        except ValueError:
            return {"erro": "Coordenadas inválidas"}, 400

        locais = db.query("""
            MATCH (l:Location)
            WHERE l.coordenadas IS NOT NULL
              AND ($q = "" OR toLower(l.nome) CONTAINS toLower($q))
            WITH l, point.distance(l.coordenadas, point({latitude: $lat, longitude: $lon})) AS distancia_m
            WHERE distancia_m <= 50000
            RETURN l.id AS id,
                   l.nome AS nome,
                   l.cidade AS cidade,
                   l.estado AS estado,
                   l.latitude AS latitude,
                   l.longitude AS longitude,
                   round(distancia_m) AS distancia_m
            ORDER BY distancia_m ASC
            LIMIT 8
        """, {"lat": lat, "lon": lon, "q": q})
        return jsonify(locais)

    locais = db.query("""
        MATCH (l:Location)
        WHERE $q = "" OR toLower(l.nome) CONTAINS toLower($q) OR toLower(l.cidade) CONTAINS toLower($q)
        RETURN l.id AS id,
               l.nome AS nome,
               l.cidade AS cidade,
               l.estado AS estado,
               l.latitude AS latitude,
               l.longitude AS longitude
        ORDER BY l.nome ASC
        LIMIT 8
    """, {"q": q})
    return jsonify(locais)