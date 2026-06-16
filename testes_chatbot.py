import json
import time
import unittest

import bancada
import chatbot
from chatbot import RoboLabChatbot


CAMINHO_TREINAMENTO = "treinamento_chatbot.json"


class Teste01BaseConhecimento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CAMINHO_TREINAMENTO, "r", encoding="utf-8") as arquivo:
            cls.base = json.load(arquivo)

    def testar_01_json_possui_campos_obrigatorios(self):
        for campo in ["tema", "saudacoes", "fallback", "perguntas"]:
            with self.subTest(campo=campo):
                self.assertIn(campo, self.base)

    def testar_02_minimo_de_7_perguntas(self):
        self.assertGreaterEqual(len(self.base["perguntas"]), 7)

    def testar_03_cada_pergunta_tem_3_variacoes(self):
        for pergunta in self.base["perguntas"]:
            with self.subTest(pergunta=pergunta["id"]):
                self.assertGreaterEqual(len(pergunta["variacoes"]), 3)

    def testar_04_cada_pergunta_tem_resposta(self):
        for pergunta in self.base["perguntas"]:
            with self.subTest(pergunta=pergunta["id"]):
                self.assertTrue(pergunta["resposta"].strip())

    def testar_05_fallback_configurado(self):
        self.assertTrue(self.base["fallback"]["resposta"].strip())


class Teste02RespostasChatbot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = RoboLabChatbot(CAMINHO_TREINAMENTO)
        cls.bot.modelo = None
        cls.base = cls.bot.base

    def testar_01_perguntas_principais(self):
        for pergunta in self.base["perguntas"]:
            with self.subTest(pergunta=pergunta["id"]):
                resposta = self.bot.responder(pergunta["pergunta"])
                self.assertEqual(resposta, pergunta["resposta"])

    def testar_02_variacoes_das_perguntas(self):
        for pergunta in self.base["perguntas"]:
            for variacao in pergunta["variacoes"]:
                with self.subTest(pergunta=pergunta["id"], variacao=variacao):
                    resposta = self.bot.responder(variacao)
                    self.assertEqual(resposta, pergunta["resposta"])

    def testar_03_saudacoes(self):
        for saudacao in self.base["saudacoes"]:
            for entrada in saudacao["entradas"]:
                with self.subTest(entrada=entrada):
                    resposta = self.bot.responder(entrada)
                    self.assertEqual(resposta, saudacao["resposta"])

    def testar_04_fallback_para_pergunta_desconhecida(self):
        resposta = self.bot.responder("qual e a capital da franca?")
        self.assertEqual(resposta, self.base["fallback"]["resposta"])

    def testar_05_mensagem_vazia(self):
        resposta = self.bot.responder("")
        self.assertIn("Digite uma pergunta", resposta)


class Teste03EndpointChat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bot_teste = RoboLabChatbot(CAMINHO_TREINAMENTO)
        bot_teste.modelo = None
        bot_teste.modelo_com_ferramentas = None

        cls.comandos_agente = {}

        def interpretar_pedido_operacional(mensagem):
            return cls.comandos_agente.get(mensagem)

        bot_teste.interpretar_pedido_operacional = interpretar_pedido_operacional
        chatbot._chatbot_padrao = bot_teste

        from assistente import servico

        cls.cliente = servico.test_client()
        cls.base = bot_teste.base

    def setUp(self):
        self.comandos_agente.clear()
        bancada.atuar("desligar", "sistema")

    def testar_01_endpoint_chat_responde_pergunta(self):
        resposta = self.cliente.post(
            "/chat",
            json={"mensagem": "Para que serve o monitoramento de energia?"},
        )

        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados["resposta"], self.base["perguntas"][4]["resposta"])
        self.assertEqual(dados["tipo"], "chat")
        self.assertFalse(bancada.get_estado()["ligada"])

    def testar_02_endpoint_chat_rejeita_mensagem_invalida(self):
        resposta = self.cliente.post("/chat", json={"mensagem": 123})

        self.assertEqual(resposta.status_code, 400)
        self.assertIn("erro", resposta.get_json())

    def testar_03_endpoint_chat_executa_comando_por_ferramenta_do_agente(self):
        mensagem = "ligue a bancada para comecarmos"
        self.comandos_agente[mensagem] = {"acao": "ligar", "objeto": "sistema"}

        resposta = self.cliente.post("/chat", json={"mensagem": mensagem})

        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados["tipo"], "comando")
        self.assertEqual(dados["acao"], "ligar")
        self.assertEqual(dados["objeto"], "sistema")
        time.sleep(0.1)
        self.assertTrue(bancada.get_estado()["ligada"])

    def testar_04_endpoint_chat_bloqueia_comando_nao_permitido(self):
        mensagem = "ligue o monitoramento de energia"
        self.comandos_agente[mensagem] = {"acao": "ligar", "objeto": "energia"}

        resposta = self.cliente.post("/chat", json={"mensagem": mensagem})

        self.assertEqual(resposta.status_code, 200)
        dados = resposta.get_json()
        self.assertEqual(dados["tipo"], "chat")
        self.assertIsNone(dados["acao"])
        self.assertFalse(bancada.get_estado()["ligada"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
