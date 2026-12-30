# Hybrid Scraping Engine

*Estudo comparativo de estratégias determinísticas, semânticas e híbridas para extração de dados da web.*

Quando vale a pena combinar seletores CSS e XPath com modelos de linguagem (LLMs) para extrair dados da web?

O estudo parte de um problema recorrente na coleta de dados: páginas de um mesmo site podem apresentar a mesma informação em estruturas diferentes. Uma regra que identifica o diretor de um filme em uma página pode falhar em outra.

O objetivo é comparar a extração por seletores, a extração por LLMs e uma abordagem híbrida sobre as mesmas páginas. A comparação vai considerar a precisão dos valores extraídos, a cobertura dos campos, o tempo de processamento e o custo por página.

## Arquitetura

```mermaid
flowchart TD
    A[Site] --> B["Web Crawling<br/>Descoberta de URLs"]
    B --> C[(Inventário de URLs e visitas)]
    C --> D[Seleção e aquisição]
    subgraph scraping["Web Scraping"]
    D --> E[(HTML e JSON brutos)]

    E --> F["Extração determinística<br/>CSS e XPath"]
    E --> G["Extração semântica<br/>LLMs"]
    E --> H["Extração híbrida<br/>Seletores e LLMs"]

    end

    F --> I[Validação]
    G --> I
    H --> I
    I --> J[(Dados estruturados)]
    I --> K[Benchmark]

    classDef implemented fill:#166534,color:#fff,stroke:#15803d
    classDef planned fill:#334155,color:#fff,stroke:#64748b,stroke-dasharray:5 5
    class B,C implemented
    class D,E,F,G,H,I,J,K planned
```

As caixas verdes indicam etapas implementadas. As caixas tracejadas representam etapas planejadas.

**Web Crawling** segue links a partir de uma URL inicial para descobrir páginas. **Web Scraping** usa URLs conhecidas para coletar conteúdo e extrair dados.

**Limite de escopo:** o engine não identifica páginas órfãs (sem links internos apontando para elas). O scraping pode processar uma página órfã se a URL já for conhecida, mas não descobre essa URL.

## Execução

Instale o Python 3.12 ou superior e o [uv](https://docs.astral.sh/uv/). Abra o terminal na raiz do projeto.

**1. Prepare o ambiente**

```bash
uv sync --locked
```

| Comando ou parâmetro | Função |
| --- | --- |
| `uv sync` | Cria ou atualiza o ambiente do projeto e instala as dependências. |
| `--locked` | Exige que o arquivo `uv.lock` esteja atualizado e impede que o comando o altere. |

**2. Execute a descoberta**

```bash
uv run scrapy crawl discovery -a max_pages=5
```

| Comando ou parâmetro | Função |
| --- | --- |
| `uv run` | Executa o comando no ambiente do projeto. |
| `scrapy crawl` | Inicia a coleta com o spider indicado. |
| `discovery` | Nome do spider de descoberta de URLs. |
| `-a` | Passa um argumento ao spider no formato `nome=valor`. |
| `max_pages=5` | Seleciona até 5 páginas para visita, incluindo a inicial. Aceita inteiros a partir de 1. O padrão é 5. |

Para visitar apenas a página inicial e listar os links encontrados nela, use `-a max_pages=1`.

## Arquivos de saída

Cada execução cria uma pasta identificada por um UUID. Cada linha dos arquivos JSONL contém um registro.

```text
data/
└── discovery/
    └── run_id=<uuid>/
        ├── discovered_urls.jsonl
        └── page_visits.jsonl
```

| Arquivo | Conteúdo |
| --- | --- |
| `discovered_urls.jsonl` | URL, primeira origem, texto do link, profundidade e horário da descoberta |
| `page_visits.jsonl` | URL solicitada, URL final, status HTTP, título, tipo de conteúdo, método e horário da visita |

## Próximas etapas

- [x] Descobrir links internos e navegar entre páginas via HTTP.
- [x] Remover fragmentos de URLs e eliminar duplicatas.
- [x] Limitar a profundidade e a quantidade de páginas selecionadas para visita.
- [x] Exportar descobertas e visitas em arquivos JSONL por execução.
- [x] Documentar a arquitetura e os contratos de dados.
- [ ] Automatizar os testes de descoberta e registrar falhas de navegação.
- [ ] Selecionar URLs do inventário e armazenar o conteúdo bruto.
- [ ] Usar Playwright quando o HTML original não contiver os links necessários.
- [ ] Extrair e validar dados localmente com CSS e XPath.
- [ ] Comparar a extração determinística com estratégias semânticas e híbridas.
