# Hybrid Scraping Engine

*Estudo comparativo de estratégias determinísticas, semânticas e híbridas para extração de dados da web.*

Quando vale a pena combinar seletores CSS e XPath com modelos de linguagem (LLMs) para extrair dados da web?

O estudo parte de um problema recorrente na coleta de dados: páginas de um mesmo site podem apresentar a mesma informação em estruturas diferentes. Uma regra que identifica o diretor de um filme em uma página pode falhar em outra.

O objetivo é comparar a extração por seletores, a extração por LLMs e uma abordagem híbrida sobre as mesmas páginas. A comparação vai considerar a precisão dos valores extraídos, a cobertura dos campos, o tempo de processamento e o custo por página.

## Arquitetura

```mermaid
flowchart TD
    A["Web Crawling<br/>Descoberta de páginas"] --> B["Web Scraping<br/>Coleta de uma amostra comum"]
    B --> C[Seletores CSS e XPath]
    B --> D[LLMs]
    B --> E[Seletores e LLMs]
    C --> F[Comparação dos resultados]
    D --> F
    E --> F

    classDef planned stroke-dasharray:5 5
    class B,C,D,E,F planned
```

A descoberta de páginas já está disponível. As etapas tracejadas fazem parte do estudo planejado.

**Web Crawling** segue links a partir de uma URL inicial para descobrir páginas. **Web Scraping** usa URLs conhecidas para coletar conteúdo e extrair dados.

**Limite de escopo:** o engine não identifica páginas órfãs (sem links internos apontando para elas). O scraping pode processar uma página órfã se a URL já for conhecida, mas não descobre essa URL.

## Execução

Instale o Python 3.12 ou superior e o `uv`. Abra o terminal na raiz do projeto.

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
uv run scrapy crawl discovery -a site=rarefilmm
```

| Comando ou parâmetro | Função |
| --- | --- |
| `uv run` | Executa o comando no ambiente do projeto. |
| `scrapy crawl` | Inicia a coleta com o spider indicado. |
| `discovery` | Nome do spider de descoberta de URLs. |
| `-a` | Passa um argumento ao spider no formato `nome=valor`. |
| `site=rarefilmm` | Seleciona a configuração do Rarefilmm no registro de sites. |

## Arquivos de saída

A **descoberta** registra as URLs encontradas. A **navegação** seleciona quais seguir. Uma **visita** registra o resultado da tentativa, inclusive em caso de falha.

Cada execução cria uma pasta identificada por um UUID. Cada linha dos arquivos JSONL contém um registro.

```text
data/
└── discovery/
    └── site=rarefilmm/
        └── run_id=<uuid>/
            ├── discovered_urls.jsonl
            └── page_visits.jsonl
```

| Arquivo | Conteúdo |
| --- | --- |
| `discovered_urls.jsonl` | URL, primeira origem, texto do link, profundidade e horário da descoberta |
| `page_visits.jsonl` | URL solicitada, sucesso ou falha, tipo de erro, método, horário e metadados da resposta quando disponíveis |

## Mapa de descoberta

Depois da coleta, gere o mapa da execução mais recente com os dois arquivos JSONL.

```powershell
uv run python -m viewer
```

Para escolher uma execução, use `uv run python -m viewer --run "data/discovery/site=<site>/run_id=<uuid>"`. O comando cria ou substitui `viewer.html` nessa pasta e imprime o caminho. Abra o arquivo no navegador com acesso à internet para carregar Cytoscape.js e Dagre via jsDelivr. Os registros ficam incorporados no HTML.

## Próximas etapas

- [x] Descobrir links internos e navegar entre páginas via HTTP.
- [x] Remover fragmentos de URLs e eliminar duplicatas.
- [x] Configurar por site os limites de navegação e as regras de inclusão e exclusão.
- [x] Exportar descobertas e visitas em arquivos JSONL por site e execução.
- [x] Visualizar os caminhos de descoberta em um mapa interativo.
- [x] Documentar a arquitetura e os contratos de dados.
- [x] Automatizar os testes de descoberta e registrar falhas de navegação.
- [ ] Selecionar URLs do inventário e armazenar o conteúdo bruto.
- [ ] Usar Playwright quando o HTML original não contiver os links necessários.
- [ ] Extrair e validar dados localmente com CSS e XPath.
- [ ] Comparar a extração determinística com estratégias semânticas e híbridas.
