# RoboLab — Chatbot de Atendimento para Laboratório de Robótica

> Trabalho avaliativo da disciplina de **Inteligência Artificial**  
> Bacharelado em Sistemas de Informação - IFBA Campus Vitória da Conquista

---

## Descrição

O **RoboLab** é um chatbot de atendimento voltado ao tema **laboratório de robótica educacional**. O objetivo principal do projeto é responder perguntas sobre uso seguro da bancada, boas práticas em experimentos, monitoramento de energia, temperatura e registro de atividades.

O chatbot utiliza **LangChain** com modelo hospedado pela **Groq**, carregando uma base de conhecimento local em JSON para orientar as respostas.

Além do chatbot, o projeto mantém um módulo complementar de comandos de voz. Esse módulo utiliza o modelo de deep learning **Wav2Vec2** para transcrever falas capturadas pelo microfone do usuário, processa tokens com **NLP** e executa ações simuladas nos subsistemas do laboratório. A interface é acessível pelo navegador, servida por um backend em **Flask**.

O chat também consegue executar comandos operacionais por texto. Para isso, o LangChain usa o modelo da Groq para classificar a intenção da mensagem e retornar um comando estruturado com `acao` e `objeto`. O backend valida se o comando é permitido antes de acionar os módulos simulados.

---

## Escopo da Avaliação

Para atender ao arquivo de avaliação da disciplina, o projeto deve ser organizado como um **robô de atendimento web**. Assim, o escopo principal passa a ser:

- responder perguntas relacionadas ao laboratório de robótica educacional;
- utilizar uma base externa em JSON para configurar perguntas, variações e respostas;
- incluir pelo menos 7 perguntas do tema, com pelo menos 3 variações para cada uma;
- expor a interação em formato de chat pelo navegador;
- manter testes automatizados para as perguntas, variações, saudações e respostas desconhecidas.

O controle por voz, o dashboard e os atuadores simulados continuam no projeto como recursos adicionais, mas não substituem o chatbot exigido pela avaliação.

---

## Objetivos do Projeto

- Aplicar técnicas de **Processamento de Linguagem Natural (PLN)** para interpretar perguntas em português.
- Construir um chatbot de atendimento configurável por arquivo JSON.
- Responder dúvidas relacionadas a segurança, uso e monitoramento de um laboratório de robótica educacional.
- Disponibilizar uma interface web em formato de chat.
- Manter o módulo de reconhecimento de fala e atuadores como funcionalidade complementar.

---

## Conceitos de IA Aplicados

| Conceito | Tecnologia / Técnica Utilizada |
|---|---|
| Chatbot de atendimento | LangChain + Groq |
| Execução de comandos pelo agente | Saída estruturada com LangChain |
| Base de conhecimento | Arquivo JSON com perguntas, variações e respostas |
| Reconhecimento de Fala (ASR) | Wav2Vec2 (`lgris/wav2vec2-large-xlsr-open-brazilian-portuguese-v2`) |
| Processamento de Linguagem Natural | Tokenização e remoção de stopwords com NLTK |
| Inferência com Redes Neurais | PyTorch + HuggingFace Transformers |
| Correspondência por palavras-chave | Algoritmo de score com mapeamento semântico |
| Aceleração por GPU | Suporte automático a CUDA (`cuda:0`) |

---

## ⚙️ Arquitetura do Sistema

```
assistente.py          ← Ponto de entrada; orquestra o sistema
│
├── chatbot.py         ← Chatbot de atendimento baseado na base JSON
├── treinamento_chatbot.json ← Perguntas, variações e respostas do tema
│
├── transcritor.py     ← Carrega e executa o modelo Wav2Vec2 (ASR)
├── inicializador_modelo.py  ← Inicialização do modelo Wav2Vec2
├── inicializador_nltk.py    ← Configuração do NLTK
│
├── bancada.py         ← Atuador: liga/desliga o sistema da bancada
├── experimento.py     ← Atuador: inicia/encerra monitoramento do experimento
├── energia.py         ← Atuador: monitora consumo energético em tempo real
├── temperatura.py     ← Atuador: monitora temperatura com alertas de limite
├── registro.py        ← Atuador: registra a atividade e gera relatório JSON
│
├── config.json        ← Mapeamento de ações e dispositivos reconhecidos por voz
│
└── public/
    ├── index.html     ← Interface web do chatbot e recursos complementares
    ├── style.css      ← Estilização (dark mode, glassmorphism)
    └── script.js      ← Lógica de interação web e comunicação com a API
```

### Fluxo Principal Esperado

```
[Mensagem do usuário no chat]
     ↓
[POST /chat]
     ↓
[Agente verifica se há pedido operacional]
     ↓
[Se houver comando válido: backend executa a ferramenta interna]
     ↓
[Se não houver comando: carrega a base JSON]
     ↓
[LangChain + Groq: interpretação da pergunta]
     ↓
[Resposta do chatbot]
     ↓
[Exibição no navegador]
```

### Fluxo Complementar de Voz

```
[Microfone] → [Captura de Áudio] → [Arquivo .wav temporário]
     ↓
[Wav2Vec2: Transcrição da fala em texto]
     ↓
[NLTK: Tokenização + Remoção de stopwords]
     ↓
[Validação de Comando: Score por palavras-chave]
     ↓
[Despacho para Atuador via Thread]
     ↓
[Atualização do Estado em Tempo Real na Interface Web]
```

---

## Comandos de Voz Reconhecidos

| Frase Exemplo | Ação |
|---|---|
| *"Ligar sistema da bancada"* | Liga o sistema principal |
| *"Desligar sistema da bancada"* | Desliga o sistema principal |
| *"Iniciar monitoramento do experimento"* | Inicia o rastreamento do experimento |
| *"Encerrar monitoramento do experimento"* | Para o rastreamento do experimento |
| *"Iniciar monitoramento de energia"* | Começa a medir consumo energético |
| *"Encerrar monitoramento de energia"* | Para a medição de energia |
| *"Iniciar monitoramento de temperatura"* | Ativa a leitura de temperatura |
| *"Encerrar monitoramento de temperatura"* | Desativa a leitura de temperatura |
| *"Iniciar registro da atividade"* | Inicia a gravação da sessão em relatório |
| *"Encerrar registro da atividade"* | Finaliza e salva o relatório em JSON |

> **Nota:** O sistema tolera variações naturais da fala. O algoritmo de validação exige correspondência de **pelo menos 2 palavras-chave** do comando para aceitá-lo.

Esses mesmos pedidos também podem ser enviados pelo chat, por exemplo: `ligue a bancada`, `inicie o monitoramento de energia` ou `encerre o registro da atividade`. No chat, quem identifica a intenção é o agente com saída estruturada; o backend apenas valida a combinação final antes de executar.

---

## Interface Web

A interface web (acessível em `http://localhost:7001`) apresenta:

- **Chatbot de Atendimento** — área de conversa para perguntas sobre o laboratório de robótica educacional.
- **Painel de Comando de Voz** — recurso complementar com botão de microfone, transcrição e feedback do comando executado.
- **Dashboard de Monitoramento** — cards com status em tempo real de todos os subsistemas (Bancada, Experimento, Energia, Temperatura e Registro).
- **Log de Eventos** — histórico das interações com timestamps.

---

## API do Chatbot

Endpoint:

```http
POST /chat
```

Corpo da requisição:

```json
{
    "mensagem": "Para que serve o monitoramento de energia?"
}
```

Resposta:

```json
{
    "resposta": "O monitoramento de energia permite acompanhar potencia e consumo durante o experimento...",
    "tipo": "chat",
    "acao": null,
    "objeto": null
}
```

Quando a mensagem é um pedido operacional claro, o mesmo endpoint pode retornar:

```json
{
    "resposta": "Sistema da bancada ligado.",
    "tipo": "comando",
    "acao": "ligar",
    "objeto": "sistema"
}
```

---

## Como os Códigos Principais Funcionam

### `chatbot.py`

Contém a lógica do robô de atendimento. Ele carrega o arquivo `treinamento_chatbot.json`, valida se a base possui tema, saudações, fallback e pelo menos 7 perguntas com 3 variações cada, e monta um contexto textual para orientar o modelo da Groq via LangChain.

O fluxo de resposta é:

1. Se a pergunta for exatamente uma pergunta, variação ou saudação cadastrada no JSON, responde direto pela base local.
2. Se não houver correspondência exata e a chave `GROQ_API_KEY` estiver configurada, envia a mensagem ao modelo Groq usando LangChain.
3. Se a Groq não estiver disponível ou a pergunta estiver fora do tema, retorna o fallback configurado no JSON.

As funções principais são:

- `RoboLabChatbot`: classe principal do chatbot.
- `responder(mensagem)`: função usada pelo backend para obter uma resposta.
- `interpretar_pedido_operacional(mensagem)`: usa saída estruturada do LangChain para detectar se a mensagem deve acionar um comando operacional e extrair `acao` e `objeto`.
- `normalizar_texto(texto)`: remove acentos, pontuação e padroniza textos para comparação.
- `_responder_com_langchain(mensagem)`: envia a pergunta para o modelo Groq com a base de conhecimento como contexto.

### `treinamento_chatbot.json`

É a base de conhecimento do robô. Ela define:

- tema do atendimento;
- saudações;
- resposta fallback;
- perguntas principais;
- variações de cada pergunta;
- respostas oficiais usadas pelo chatbot.

Esse arquivo permite alterar ou ampliar o conhecimento do robô sem modificar o código Python.

### `assistente.py`

É o backend Flask. Ele serve a interface web, expõe os endpoints da aplicação e orquestra os módulos do sistema.

Principais endpoints:

- `GET /`: entrega a página `public/index.html`.
- `GET /status`: retorna o estado dos módulos de bancada, experimento, energia, temperatura e registro.
- `POST /chat`: recebe uma mensagem textual; se o agente retornar um comando operacional estruturado, valida e executa a ação, senão chama `chatbot.responder()` e retorna a resposta do robô.
- `POST /reconhecer_comando`: recebe áudio, carrega o Wav2Vec2 sob demanda, transcreve a fala e executa comandos de voz.

No modo web, o Wav2Vec2 não é carregado ao iniciar o servidor. Ele só é carregado no primeiro uso do microfone.

### `public/index.html`

Define a estrutura da interface no navegador. A tela contém:

- área de chat;
- formulário de envio de mensagem;
- painel de comando de voz;
- cards de monitoramento;
- log de eventos.

### `public/script.js`

Controla as interações do frontend. Ele:

- envia mensagens do chat para `POST /chat`;
- adiciona mensagens do usuário e do bot no histórico;
- mantém o scroll interno do chat no final da conversa;
- captura áudio pelo navegador usando `Recorder.js`;
- envia áudio para `/reconhecer_comando`;
- consulta `/status` periodicamente para atualizar os cards.

### `public/style.css`

Define o layout e o visual da aplicação. O chat possui rolagem interna com `overflow-y: auto`, então o histórico de mensagens cresce dentro do próprio painel sem forçar a página inteira a descer.

### `testes_chatbot.py`

Contém os testes automatizados ligados ao escopo principal da avaliação. Ele valida:

- estrutura do JSON;
- mínimo de 7 perguntas;
- mínimo de 3 variações por pergunta;
- respostas das perguntas principais;
- respostas das variações;
- saudações;
- fallback;
- endpoint `/chat`.
- execução de comando pelo `/chat` quando o agente retorna uma ação operacional válida.
- bloqueio de comando não permitido antes de acionar atuadores.

Os testes não dependem da Groq, porque forçam o chatbot a usar o modo local. Isso deixa a validação estável e rápida.

---

## Como Executar

### Pré-requisitos

- Python 3.10+
- Chave de API da Groq em `GROQ_API_KEY`
- Microfone funcional
- GPU com CUDA (opcional, mas recomendado para melhor desempenho de transcrição)

### 1. Criar e ativar o ambiente virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 2. Instalar as dependências

```bash
pip install -r requirements.txt
```

> ⚠️ O modelo Wav2Vec2 (~1.2 GB) não é carregado ao iniciar o servidor web. Ele será baixado/carregado automaticamente apenas no primeiro uso do comando de voz.

### 3. Configurar variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto com:

```env
GROQ_API_KEY=sua_chave_groq_aqui
GROQ_MODEL=llama-3.1-8b-instant
```

O arquivo `.env` não deve ser enviado junto com o código-fonte.

### 4. Inicializar os dados do NLTK

```bash
python inicializador_nltk.py
```

### 5. Iniciar o assistente

```bash
python assistente.py
```

### 6. Acessar a interface

Abra o navegador e acesse:

```
http://localhost:7001
```

---

## Dependências

| Pacote | Finalidade |
|---|---|
| `torch` | Framework de deep learning (inferência do modelo) |
| `torchaudio` | Carregamento e reamostragem de áudio |
| `transformers` | Carregamento do modelo Wav2Vec2 via Hugging Face |
| `langchain` | Orquestração do chatbot |
| `langchain-groq` | Integração do LangChain com modelos da Groq |
| `python-dotenv` | Carregamento local das variáveis do arquivo `.env` |
| `flask` | Servidor web e API REST |
| `nltk` | Tokenização e stopwords em português |
| `sounddevice` | Captura de áudio pelo microfone |
| `soundfile` (PySoundFile) | Leitura e escrita de arquivos de áudio |

---

## 📁 Estrutura de Diretórios

```
assistente virtual web/
├── assistente.py
├── bancada.py
├── chatbot.py
├── config.json
├── .env.example
├── energia.py
├── experimento.py
├── inicializador_modelo.py
├── inicializador_nltk.py
├── registro.py
├── requirements.txt
├── temperatura.py
├── treinamento_chatbot.json
├── testes_chatbot.py
├── transcritor.py
├── testes.py
├── testar_gpu.py
├── audios/           ← Áudios de referência para testes
├── public/           ← Interface web (HTML, CSS, JS)
├── relatorios/       ← Relatórios JSON gerados automaticamente
└── temp/             ← Arquivos de áudio temporários (descartados após uso)
```

> O diretório `venv/`, o arquivo `.env` e os caches Python não devem ser enviados na entrega. Eles são ignorados pelo `.gitignore`.

---

## Testes

O arquivo `testes_chatbot.py` valida os requisitos centrais do robô de atendimento:

- estrutura do JSON de treinamento;
- mínimo de 7 perguntas;
- mínimo de 3 variações por pergunta;
- respostas das perguntas principais;
- respostas das variações;
- saudações;
- fallback;
- endpoint `/chat`.

Para executar:

```bash
python testes_chatbot.py
```

O arquivo `testes.py` contém testes automatizados para validar:

- A transcrição dos áudios de referência pelo modelo Wav2Vec2.
- A acurácia da correspondência entre transcrição e comandos esperados.
- O comportamento de cada módulo atuador.

Para executar:

```bash
python testes.py
```

---

## Modos de Operação

O sistema suporta dois modos, configuráveis diretamente em `assistente.py`:

| Modo | Descrição |
|---|---|
| `MODO_WEB` (padrão) | Interface gráfica no navegador com API REST; inicia o chatbot sem carregar o modelo de voz |
| `MODO_LINHA_DE_COMANDO` | Loop contínuo de captura e transcrição no terminal; carrega o modelo Wav2Vec2 na inicialização |

No modo web, o endpoint `/chat` funciona sem carregar o modelo Wav2Vec2. O carregamento pesado de voz acontece sob demanda quando o usuário usa o microfone.

---

## Checklist de Entrega

- Enviar os arquivos-fonte Python, HTML, CSS, JavaScript, JSON e `requirements.txt`.
- Enviar `.env.example`, mas não enviar `.env`.
- Não enviar `venv/`, `__pycache__/` nem arquivos temporários gerados em execução.
- Conferir se `python testes_chatbot.py` passa antes de entregar.
- Gravar um vídeo demonstrando tema, interface web, perguntas principais, variações, fallback e testes.

---

## Autores

Desenvolvido com base em um projeto de _Luís Paulo da Silva Carvalho_ por _Ana Karolina Disigant Reis_ como trabalho avaliativo da disciplina de **Inteligência Artificial**.

---

## Licença

Projeto acadêmico — uso educacional.
