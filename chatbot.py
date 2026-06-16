import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Literal


CAMINHO_TREINAMENTO = "treinamento_chatbot.json"
TAMANHO_MINIMO_PALAVRA = 4
SCORE_MINIMO = 2
MODELO_GROQ_PADRAO = "llama-3.1-8b-instant"


def normalizar_texto(texto):
    texto = texto.strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(char for char in texto if not unicodedata.combining(char))
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def tokenizar(texto):
    return {
        token
        for token in normalizar_texto(texto).split()
        if len(token) >= TAMANHO_MINIMO_PALAVRA
    }


class RoboLabChatbot:
    def __init__(self, caminho_treinamento=CAMINHO_TREINAMENTO):
        self.caminho_treinamento = Path(caminho_treinamento)
        self.base = self._carregar_base()
        self.fallback = self.base["fallback"]["resposta"]
        self.respostas_por_entrada = {}
        self.perguntas_indexadas = []
        self.modelo = None
        self.modelo_com_ferramentas = None
        self.classificador_comandos = None
        self.extrator_comandos = None
        self.contexto = ""

        self._indexar_base()
        self.contexto = self._montar_contexto()
        self._inicializar_langchain_groq()

    def _carregar_base(self):
        with self.caminho_treinamento.open("r", encoding="utf-8") as arquivo:
            base = json.load(arquivo)

        self._validar_base(base)
        return base

    def _validar_base(self, base):
        campos_obrigatorios = ["tema", "saudacoes", "fallback", "perguntas"]
        for campo in campos_obrigatorios:
            if campo not in base:
                raise ValueError(f"Campo obrigatorio ausente no treinamento: {campo}")

        if len(base["perguntas"]) < 7:
            raise ValueError("A base precisa ter pelo menos 7 perguntas.")

        for pergunta in base["perguntas"]:
            if len(pergunta.get("variacoes", [])) < 3:
                raise ValueError(
                    f"A pergunta {pergunta.get('id', '<sem id>')} precisa ter pelo menos 3 variacoes."
                )

            if not pergunta.get("resposta"):
                raise ValueError(f"A pergunta {pergunta.get('id', '<sem id>')} nao possui resposta.")

    def _indexar_base(self):
        for saudacao in self.base["saudacoes"]:
            resposta = saudacao["resposta"]
            for entrada in saudacao["entradas"]:
                self._registrar_entrada(entrada, resposta)

        for pergunta in self.base["perguntas"]:
            resposta = pergunta["resposta"]
            entradas = [pergunta["pergunta"], *pergunta["variacoes"]]

            for entrada in entradas:
                self._registrar_entrada(entrada, resposta)

    def _registrar_entrada(self, entrada, resposta):
        entrada_normalizada = normalizar_texto(entrada)
        self.respostas_por_entrada[entrada_normalizada] = resposta
        self.perguntas_indexadas.append(
            {
                "entrada": entrada,
                "normalizada": entrada_normalizada,
                "tokens": tokenizar(entrada),
                "resposta": resposta,
            }
        )

    def _montar_contexto(self):
        linhas = [
            f"Tema: {self.base['tema']}",
            f"Descricao: {self.base.get('descricao', '')}",
            "",
            "Saudacoes:",
        ]

        for saudacao in self.base["saudacoes"]:
            linhas.append(f"- Entradas: {', '.join(saudacao['entradas'])}")
            linhas.append(f"  Resposta: {saudacao['resposta']}")

        linhas.append("")
        linhas.append("Perguntas e respostas:")

        for pergunta in self.base["perguntas"]:
            entradas = [pergunta["pergunta"], *pergunta["variacoes"]]
            linhas.append(f"- Categoria: {pergunta['categoria']}")
            linhas.append(f"  Entradas: {', '.join(entradas)}")
            linhas.append(f"  Resposta: {pergunta['resposta']}")

        linhas.append("")
        linhas.append(f"Fallback: {self.fallback}")

        return "\n".join(linhas)

    def _inicializar_langchain_groq(self):
        try:
            from dotenv import load_dotenv
            from langchain_groq import ChatGroq
            from pydantic import BaseModel, Field
        except Exception:
            return

        load_dotenv()

        if not os.getenv("GROQ_API_KEY"):
            return

        try:
            self.modelo = ChatGroq(
                model=os.getenv("GROQ_MODEL", MODELO_GROQ_PADRAO),
                temperature=0,
                max_tokens=450,
                timeout=30,
                max_retries=2,
            )

            class DecisaoPedidoOperacional(BaseModel):
                tipo: Literal["chat", "comando"] = Field(
                    description="Use 'comando' para pedido operacional claro ou 'chat' para pergunta, duvida ou conversa."
                )

            class ComandoOperacional(BaseModel):
                acao: str = Field(
                    description="Uma das acoes permitidas: ligar, desligar, iniciar ou encerrar."
                )
                objeto: str = Field(
                    description="Um dos objetos permitidos: sistema, experimento, energia, temperatura ou atividade."
                )

            self.classificador_comandos = self.modelo.with_structured_output(DecisaoPedidoOperacional)
            self.extrator_comandos = self.modelo.with_structured_output(ComandoOperacional)
        except Exception as erro:
            print(f"[CHATBOT] LangChain/Groq indisponivel: {erro}")
            self.modelo = None
            self.modelo_com_ferramentas = None
            self.classificador_comandos = None
            self.extrator_comandos = None

    def responder(self, mensagem):
        mensagem = (mensagem or "").strip()
        if not mensagem:
            return "Digite uma pergunta sobre o laboratorio de robotica para que eu possa ajudar."

        mensagem_normalizada = normalizar_texto(mensagem)
        resposta_exata = self.respostas_por_entrada.get(mensagem_normalizada)
        if resposta_exata:
            return resposta_exata

        if self.modelo:
            resposta_modelo = self._responder_com_langchain(mensagem)
            if resposta_modelo:
                return resposta_modelo

        return self._responder_localmente(mensagem)

    def interpretar_pedido_operacional(self, mensagem):
        mensagem = (mensagem or "").strip()
        if not mensagem or not self.classificador_comandos or not self.extrator_comandos:
            return None

        prompt_classificador = (
            "Voce e o roteador operacional do RoboLab. O RoboLab controla uma simulacao de bancada, "
            "monitoramentos e registro de atividade pela propria aplicacao. "
            "Sua tarefa e decidir se a mensagem deve acionar uma ferramenta ou seguir para atendimento. "
            "Classifique como comando quando o usuario pedir uma execucao direta, mesmo com linguagem natural, "
            "educada ou informal. Pedidos para ligar, ativar, desligar, desativar, iniciar, comecar, encerrar, "
            "parar ou finalizar algum recurso sao comandos. "
            "Nao transforme comando em conselho de seguranca; a validacao e a execucao ficam no backend. "
            "Classifique como chat quando for pergunta, explicacao, duvida, saudacao, consulta sobre funcionamento "
            "ou pedido sem alvo operacional claro. Perguntas com 'como', 'para que', 'por que', 'qual' ou "
            "'explique' normalmente sao chat. "
            "Exemplos de comando: 'liga a bancada', 'ligue a bancada', 'pode ligar a bancada', "
            "'ativa o sistema', 'desliga a bancada', 'desligue a bancada', "
            "'inicie o monitoramento de energia', 'comeca o monitoramento do experimento', "
            "'pare o monitoramento de temperatura', 'encerre o registro da atividade'. "
            "Exemplos de chat: 'para que serve a bancada?', 'como funciona o monitoramento?', "
            "'explique o registro de atividade', 'quais cuidados antes de ligar a bancada?'."
        )

        try:
            decisao = self.classificador_comandos.invoke(
                [
                    ("system", prompt_classificador),
                    ("human", mensagem),
                ]
            )
        except Exception as erro:
            print(f"[CHATBOT] Erro ao classificar pedido operacional: {erro}")
            return None

        if getattr(decisao, "tipo", "") != "comando":
            return None

        prompt_extrator = (
            "Voce converte um pedido operacional do RoboLab em um comando estruturado. "
            "A mensagem ja foi classificada como comando, entao retorne a acao e o objeto corretos. "
            "Mapeie pedidos equivalentes para as acoes ligar, desligar, iniciar ou encerrar. "
            "Mapeie bancada para objeto sistema. "
            "Mapeie sistema principal para objeto sistema. "
            "Mapeie ligar, liga, ligue, ativar, ativa e ative para acao ligar. "
            "Mapeie desligar, desliga, desligue, desativar, desativa e desative para acao desligar. "
            "Mapeie iniciar, inicia, inicie, comecar, comeca e comece para acao iniciar. "
            "Mapeie encerrar, encerra, encerre, parar, para, pare, finalizar, finaliza e finalize para acao encerrar. "
            "Mapeie monitoramento do experimento para experimento. "
            "Mapeie monitoramento de energia para energia. "
            "Mapeie monitoramento de temperatura para temperatura. "
            "Mapeie registro ou relatorio de atividade para atividade."
        )

        try:
            comando = self.extrator_comandos.invoke(
                [
                    ("system", prompt_extrator),
                    ("human", mensagem),
                ]
            )
        except Exception as erro:
            print(f"[CHATBOT] Erro ao interpretar comando operacional: {erro}")
            return None

        return {
            "acao": getattr(comando, "acao", None),
            "objeto": getattr(comando, "objeto", None),
        }

    def _responder_com_langchain(self, mensagem):
        prompt_sistema = (
            "Você e o RoboLab, um chatbot de atendimento para laboratorio de robotica educacional. "
            "Responda em portugues do Brasil, com clareza, frases curtas e acentuação correta. "
            "Nao use listas numeradas, markdown ou explicacoes longas. "
            "Quando o usuario fizer uma pergunta sobre seguranca, explique os cuidados pela base. "
            "Quando o usuario pedir diretamente para ligar, desligar, iniciar, encerrar, parar ou finalizar "
            "um recurso da bancada, isso e um comando operacional do sistema, nao uma pergunta de seguranca. "
            "Nesse caso, nao diga que nao pode ajudar e nao escreva um procedimento longo; responda de forma curta "
            "que esse pedido deve ser executado pelo controle operacional do RoboLab. "
            "Use somente a base de conhecimento abaixo. "
            "Se a pergunta nao estiver relacionada ao tema ou nao puder ser respondida pela base, "
            f"responda exatamente: {self.fallback}\n\n"
            f"Base de conhecimento:\n{self.contexto}"
        )

        try:
            resposta = self.modelo.invoke(
                [
                    ("system", prompt_sistema),
                    ("human", mensagem),
                ]
            )
        except Exception as erro:
            print(f"[CHATBOT] Erro ao consultar Groq: {erro}")
            return None

        conteudo = getattr(resposta, "content", "")
        return self._limpar_resposta_modelo(conteudo) if conteudo else None

    def _limpar_resposta_modelo(self, conteudo):
        conteudo = re.sub(r"<think>.*?</think>", "", conteudo, flags=re.DOTALL | re.IGNORECASE)
        conteudo = conteudo.strip()
        return conteudo or None

    def _responder_localmente(self, mensagem):
        mensagem_normalizada = normalizar_texto(mensagem)
        resposta_exata = self.respostas_por_entrada.get(mensagem_normalizada)
        if resposta_exata:
            return resposta_exata

        resposta_por_tokens = self._responder_por_tokens(mensagem)
        if resposta_por_tokens:
            return resposta_por_tokens

        return self.fallback

    def _responder_por_tokens(self, mensagem):
        tokens_mensagem = tokenizar(mensagem)
        if not tokens_mensagem:
            return None

        melhor_item = None
        melhor_score = 0

        for item in self.perguntas_indexadas:
            score = len(tokens_mensagem.intersection(item["tokens"]))
            if score > melhor_score:
                melhor_score = score
                melhor_item = item

        if melhor_item and melhor_score >= SCORE_MINIMO:
            return melhor_item["resposta"]

        return None


_chatbot_padrao = None


def obter_chatbot():
    global _chatbot_padrao

    if _chatbot_padrao is None:
        _chatbot_padrao = RoboLabChatbot()

    return _chatbot_padrao


def responder(mensagem):
    return obter_chatbot().responder(mensagem)


def interpretar_pedido_operacional(mensagem):
    return obter_chatbot().interpretar_pedido_operacional(mensagem)


if __name__ == "__main__":
    print("RoboLab Chatbot iniciado. Digite 'sair' para encerrar.")

    while True:
        entrada = input("> ")
        if normalizar_texto(entrada) in {"sair", "exit", "quit"}:
            break

        print(responder(entrada))
