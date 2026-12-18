"""Testes HTTP da API. Execute com python -m unittest tests.teste_api."""

import base64
import unittest
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from api_server import app


class TesteSelecaoArtefato(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preset = Path(__file__).resolve().parents[1] / 'modulos_config' / '_preset_SMD_0603.yaml'
        cls.dados = yaml.safe_load(preset.read_text(encoding='utf-8'))
        cls.client = TestClient(app)

    def test_rejeita_seletor_desconhecido(self):
        entradas = {
            '/api/gerar': {'dados': self.dados},
            '/api/batch': {'componentes': [self.dados]},
        }
        for rota, entrada in entradas.items():
            for seletor in ('footprit', ''):
                with self.subTest(rota=rota, seletor=seletor):
                    resposta = self.client.post(rota, json={**entrada, 'apenas': seletor})
                    self.assertEqual(resposta.status_code, 422)
                    self.assertEqual(resposta.json()['detail'][0]['loc'], ['body', 'apenas'])

    def test_gera_somente_o_footprint_pedido(self):
        resposta = self.client.post('/api/gerar', json={'dados': self.dados, 'apenas': 'footprint'})
        self.assertEqual(resposta.status_code, 200)
        resultado = resposta.json()
        self.assertTrue(resultado['ok'], resultado['erros'])
        self.assertEqual(set(resultado['arquivos']), {'kicad_mod'})
        self.assertTrue(base64.b64decode(resultado['arquivos']['kicad_mod']).startswith(b'(footprint '))

    def test_batch_gera_somente_o_simbolo_pedido(self):
        resposta = self.client.post('/api/batch', json={'componentes': [self.dados], 'apenas': 'symbol'})
        self.assertEqual(resposta.status_code, 200)
        resultado = resposta.json()
        self.assertEqual((resultado['total'], resultado['sucesso'], resultado['falha']), (1, 1, 0))
        arquivos = resultado['resultados'][0]['arquivos']
        self.assertEqual(set(arquivos), {'kicad_sym'})
        self.assertTrue(base64.b64decode(arquivos['kicad_sym']).startswith(b'(kicad_symbol_lib'))
