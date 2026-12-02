"""Configuracao local da ROI. Salvar nao inicia ciclo nem muda a IA em execucao."""
import hmac
import secrets
from flask import jsonify, render_template, request, abort
import config as cfg
from roi_estacao3 import carregar, salvar
from supervisorio.database import conexao_leitura, ler_estado_estacao
from supervisorio.camera_web import arquivo_recente, caminho_preview


def registrar_roi(app, banco, image_dir, somente_leitura, simulacao):
    token=secrets.token_hex(32)
    def local():
        return request.remote_addr in ("127.0.0.1", "::1")
    def estado():
        with conexao_leitura(banco, preparar=False) as conn:
            return ler_estado_estacao(conn)
    def permitido(e):
        return (local() and not somente_leitura and not simulacao and not cfg.USE_SERIAL
                and cfg.INSPECTION_MODE == "manual" and e.get("online")
                and e.get("origem") == "real" and e.get("serial") == "desabilitada"
                and e.get("roi_modo_manual") is True and e.get("camera") is True
                and e.get("estado") in ("AGUARDANDO","CONCLUIDO")
                and arquivo_recente(caminho_preview(image_dir)))
    @app.get("/roi")
    def roi_pagina():
        if not local() or somente_leitura or simulacao:
            abort(403)
        return render_template("roi.html", roi_token=token)
    @app.get("/api/roi")
    def roi_estado():
        if not local() or somente_leitura or simulacao:
            abort(403)
        e=estado()
        try:
            d=carregar()
            erro=None
        except (OSError,ValueError) as exc:
            d=None; erro=str(exc)
        return jsonify(salva=d, aplicada=e.get("roi_aplicada") if e.get("online") else None,
                       editar=bool(permitido(e)), erro=erro, camera=cfg.CAM_INDEX,
                       largura=e.get("roi_largura"), altura=e.get("roi_altura"),
                       dentro=e.get("roi_dentro"), fora=e.get("roi_fora"), borda=e.get("roi_borda"))
    @app.post("/api/roi")
    def roi_salvar():
        if not hmac.compare_digest(request.headers.get("X-ROI-Token",""),token):
            abort(403)
        e=estado()
        if not permitido(e):
            return jsonify(erro="Use a inferencia em modo manual, com Serial desabilitada e sem ciclo ativo."),409
        d=request.get_json(silent=True)
        if not isinstance(d,dict):
            return jsonify(erro="Configuracao invalida."),400
        largura,altura=e.get("roi_largura"),e.get("roi_altura")
        if not largura or not altura or e.get("roi_camera") != cfg.CAM_INDEX:
            return jsonify(erro="Camera nao confirmada. Reinicie a inferencia."),409
        if type(d.get("aspecto")) not in (int,float) or not .98 <= d["aspecto"]/(largura/altura) <= 1.02:
            return jsonify(erro="A proporcao da imagem mudou. Capture outra previa."),409
        try:
            d=salvar({**d,"camera":cfg.CAM_INDEX,"aspecto":largura/altura})
        except (ValueError,OSError) as exc:
            return jsonify(erro=str(exc)),400
        return jsonify(salva=d,mensagem="ROI salva. Reinicie a inferencia para aplicar.")
