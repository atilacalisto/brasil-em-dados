# Brasil em Dados

API RESTful para explorar dados abertos do Brasil: estados, municípios, população, PIB e IDHM. Os dados são coletados das APIs públicas do IBGE e do Ipeadata por um script de ETL, armazenados no MongoDB e disponibilizados por uma API construída com FastAPI.

Trabalho Prático 3 (Construção de API com Dados Abertos) da disciplina QXD0099 - Desenvolvimento de Software para Persistência, Universidade Federal do Ceará, Campus Quixadá. Professor: Francisco Victor da Silva Pinheiro.

Equipe: Agenor Moraes Holanda Filho, Atila Pereira Calisto e Pedro Virgínio Maciel Alcântara Mendonça.

## Funcionalidades

- CRUD completo de estados, municípios, população, PIB e IDHM
- Filtros por município, UF, região, mesorregião, nome, faixa de população e intervalo de anos
- Paginação (`skip` e `limit`) e ordenação (`sort`, com prefixo `-` para ordem decrescente)
- Operações em lote na população (atualização e exclusão por ano)
- Agregações: municípios mais populosos, série histórica, média de PIB por estado, PIB por região, ranking de IDHM e visão completa de um município
- Gráfico de evolução populacional gerado com Matplotlib (retorna imagem)
- Health check da API e da conexão com o banco
- Validação de entradas (código de UF, código IBGE, anos, paginação e termos de busca)
- Middleware que registra o tempo de cada requisição no log e no cabeçalho `X-Process-Time-Ms`
- Índices no MongoDB criados automaticamente ao iniciar a aplicação

## Tecnologias

- Python 3
- FastAPI e Uvicorn
- MongoDB 7 (via Docker) e PyMongo
- Pydantic e pydantic-settings
- Matplotlib
- Requests (ETL)
- Pytest (testes)

## Fontes de dados

| Dado | Fonte | Link |
|------|-------|------|
| Estados e municípios | IBGE, API de Localidades | https://servicodados.ibge.gov.br/api/v1/localidades/estados |
| População estimada | IBGE, Estimativas de População (tabela 6579, variável 9324) | https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/-1/variaveis/9324?localidades=N6[all] |
| PIB dos municípios | IBGE, PIB dos Municípios (tabela 5938, variável 37, PIB a preços correntes em mil reais) | https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/-1/variaveis/37?localidades=N6[all] |
| IDHM | Atlas do Desenvolvimento Humano, via API OData v4 do Ipeadata (séries ADH_IDHM / IDHM) | https://www.ipeadata.gov.br/api/odata4/ |

Documentação das APIs do IBGE: https://servicodados.ibge.gov.br/api/docs

O IDHM não está disponível nas APIs de agregados do IBGE, por isso a coleção é alimentada pelo Ipeadata, que publica os dados do Atlas do Desenvolvimento Humano.

## Coleta e preparação dos dados (ETL)

O script `scripts/etl.py` faz todo o processo de importação:

1. Extração: consulta as APIs listadas acima com a biblioteca `requests`.
2. Transformação e limpeza: descarta valores ausentes do IBGE (`-` e `...`), converte textos para números, valida códigos IBGE de 7 dígitos, normaliza o IDHM para a escala de 0 a 1, classifica o IDHM em faixas (Muito baixo, Baixo, Médio, Alto, Muito alto) e calcula o PIB per capita a partir da população do mesmo ano.
3. Carga: apaga as coleções antigas para evitar duplicatas e insere os documentos com `insert_many()`, em lotes de 5.000 registros nas coleções maiores.

## Modelagem dos dados

O banco possui 5 coleções, cada uma com pelo menos 8 atributos.

### estados

| Atributo | Tipo | Descrição |
|----------|------|-----------|
| `_id` | String | Código IBGE da UF |
| `codigo_uf` | String | Código IBGE da UF (ex.: "23") |
| `nome` | String | Nome do estado |
| `sigla` | String | Sigla (ex.: "CE") |
| `regiao` | String | Região (ex.: "Nordeste") |
| `populacao_total` | Number | População total |
| `pib_total` | Number | PIB total |
| `area_km2` | Number | Área territorial |
| `numero_municipios` | Number | Quantidade de municípios |
| `idhm_medio` | Number | IDHM médio dos municípios |

### municipios

| Atributo | Tipo | Descrição |
|----------|------|-----------|
| `_id` | String | Código IBGE do município (ex.: "2311306") |
| `codigo_ibge` | String | Código IBGE do município |
| `nome` | String | Nome do município |
| `uf_id` | String | Referência a `estados.codigo_uf` |
| `mesorregiao` | String | Mesorregião |
| `microrregiao` | String | Microrregião |
| `regiao_imediata` | String | Região geográfica imediata |
| `regiao_intermediaria` | String | Região geográfica intermediária |
| `area_km2` | Number | Área territorial |
| `latitude` / `longitude` | Number | Coordenadas |

### populacao

| Atributo | Tipo | Descrição |
|----------|------|-----------|
| `_id` | ObjectId | Identificador interno |
| `municipio_id` | String | Referência a `municipios._id` |
| `ano` | Number | Ano de referência |
| `populacao_estimada` | Number | População residente estimada |
| `populacao_censo` | Number | População do Censo, quando aplicável |
| `fonte` | String | Origem do dado |
| `data_referencia` | Date | 1º de julho do ano de referência |
| `taxa_crescimento` | Number | Taxa de crescimento em relação ao ano anterior |

### pib

| Atributo | Tipo | Descrição |
|----------|------|-----------|
| `_id` | ObjectId | Identificador interno |
| `municipio_id` | String | Referência a `municipios._id` |
| `ano` | Number | Ano de referência |
| `pib_total` | Number | PIB a preços correntes (mil reais) |
| `pib_per_capita` | Number | PIB per capita (calculado no ETL) |
| `va_agropecuaria` | Number | Valor adicionado da agropecuária |
| `va_industria` | Number | Valor adicionado da indústria |
| `va_servicos` | Number | Valor adicionado dos serviços |
| `va_administracao_publica` | Number | Valor adicionado da administração pública |
| `impostos` | Number | Impostos líquidos |

### idhm

| Atributo | Tipo | Descrição |
|----------|------|-----------|
| `_id` | ObjectId | Identificador interno |
| `municipio_id` | String | Referência a `municipios._id` |
| `ano` | Number | Ano de referência (ex.: 2010) |
| `idhm_geral` | Number | IDHM geral |
| `idhm_renda` | Number | Dimensão renda |
| `idhm_longevidade` | Number | Dimensão longevidade |
| `idhm_educacao` | Number | Dimensão educação |
| `fonte` | String | Origem do dado |
| `classificacao` | String | Faixa de desenvolvimento (ex.: "Médio") |
| `metodologia` | String | Resumo metodológico |

### Relacionamentos

| Relacionamento | Tipo | Implementação |
|----------------|------|---------------|
| estados → municipios | 1:N | Referência por `municipios.uf_id` |
| municipios → populacao | 1:N | Referência por `populacao.municipio_id` |
| municipios → pib | 1:N | Referência por `pib.municipio_id` |
| municipios → idhm | 1:N (1:1 por ano) | Referência por `idhm.municipio_id` |
| municipios ↔ populacao / pib / idhm | combinação em consulta | `$lookup` nas agregações |

### Justificativa das decisões de modelagem

As divisões regionais (mesorregião, microrregião, regiões imediata e intermediária) ficam incorporadas no próprio documento do município, porque mudam muito pouco e quase sempre são consultadas junto com ele.

População, PIB e IDHM ficam em coleções separadas, ligadas ao município por referência. São séries temporais que crescem a cada ano e costumam ser consultadas de forma isolada (rankings, médias por ano, filtros por faixa). Com referência, um novo ano é só um novo documento, sem alterar o município e sem deixar o documento dele crescer sem limite.

A relação entre estado e município também usa referência, já que um estado tem centenas de municípios e incorporá-los geraria documentos muito grandes e duplicação de dados.

Os municípios usam o próprio código IBGE como `_id`, o que facilita as buscas diretas e os `$lookup` com as outras coleções.

Para otimizar as consultas mais frequentes, são criados índices compostos em `(municipio_id, ano)` nas coleções `populacao`, `pib` e `idhm`, além de índices em `municipios.uf_id` e `estados.codigo_uf`.

## Estrutura do projeto

```
brasil-em-dados/
├── app/
│   ├── core/          # configuração, banco, logs, middleware, validadores e utilitários
│   ├── models/        # modelos Pydantic (estado, município, população, PIB, IDHM)
│   ├── routes/        # rotas da API
│   ├── services/      # regras de negócio e acesso ao MongoDB
│   └── main.py        # ponto de entrada da aplicação
├── scripts/
│   └── etl.py         # extração dos dados do IBGE/Ipeadata e carga no MongoDB
├── tests/             # testes unitários
├── docker-compose.yml # container do MongoDB
├── requirements.txt
└── .env.example
```

## Como executar

### 1. Clonar o repositório

```bash
git clone https://github.com/atilacalisto/brasil-em-dados.git
cd brasil-em-dados
```

### 2. Criar o ambiente virtual e instalar as dependências

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

```bash
cp .env.example .env
```

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `MONGO_URI` | `mongodb://localhost:27017` | URI de conexão com o MongoDB |
| `MONGO_DB_NAME` | `brasil_em_dados` | Nome do banco de dados |
| `LOG_LEVEL` | `INFO` | Nível de log da aplicação |

### 4. Subir o MongoDB

```bash
docker compose up -d
```

### 5. Carregar os dados (ETL)

```bash
python -m scripts.etl
```

O script baixa os dados das APIs públicas, apaga as coleções existentes e insere tudo novamente. Pode levar alguns minutos, pois consulta os municípios de todos os estados.

### 6. Iniciar a API

```bash
uvicorn app.main:app --reload
```

A API fica disponível em `http://localhost:8000`.

- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints

### Estados `/estados`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/estados/` | Lista os estados |
| GET | `/estados/{codigo_uf}` | Detalha um estado (código de 2 dígitos) |
| POST | `/estados/` | Cria um estado |
| PUT | `/estados/{codigo_uf}` | Atualiza um estado |
| DELETE | `/estados/{codigo_uf}` | Remove um estado |

### Municípios `/municipios`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/municipios/` | Lista municípios com filtros (`uf_id`, `regiao`, `mesorregiao`, `nome`, `pop_min`, `pop_max`) |
| GET | `/municipios/{codigo_ibge}` | Detalha um município (código IBGE de 7 dígitos) |
| POST | `/municipios/` | Cria um município |
| PUT | `/municipios/{codigo_ibge}` | Atualiza um município |
| DELETE | `/municipios/{codigo_ibge}` | Remove um município |

### População `/populacao`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/populacao/` | Lista registros com filtros (`municipio_id`, `ano_inicio`, `ano_fim`, `pop_min`, `pop_max`, `ano_ignorado`, `ano_ou_1` e `ano_ou_2`) |
| GET | `/populacao/{id}` | Detalha um registro |
| POST | `/populacao/` | Cria um registro |
| PUT | `/populacao/{id}` | Atualiza um registro |
| DELETE | `/populacao/{id}` | Remove um registro |
| PATCH | `/populacao/lote?ano=&nova_fonte=` | Atualiza a fonte de todos os registros de um ano |
| DELETE | `/populacao/lote?ano=` | Remove todos os registros de um ano |

### PIB `/pib`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/pib/` | Lista registros com filtros (`municipio_id`, `ano_inicio`, `ano_fim`) |
| GET | `/pib/{id}` | Detalha um registro |
| POST | `/pib/` | Cria um registro |
| PUT | `/pib/{id}` | Atualiza um registro |
| DELETE | `/pib/{id}` | Remove um registro |

### IDHM `/idhm`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/idhm/` | Lista registros com filtros (`municipio_id`, `ano`, `ano_inicio`, `ano_fim`, `classificacao`) |
| GET | `/idhm/ranking` | Ranking dos municípios por IDHM |
| GET | `/idhm/{id}` | Detalha um registro |
| POST | `/idhm/` | Cria um registro |
| PUT | `/idhm/{id}` | Atualiza um registro |
| DELETE | `/idhm/{id}` | Remove um registro |

### Agregações `/agregacoes`

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/agregacoes/top-municipios-populosos` | Municípios mais populosos (`limite` de 1 a 50) |
| GET | `/agregacoes/serie-historica/{codigo_ibge}` | Série histórica de um município |
| GET | `/agregacoes/grafico-populacao/{codigo_ibge}` | Gráfico da evolução populacional (imagem) |
| GET | `/agregacoes/media-pib-por-estado` | Média do PIB por estado |
| GET | `/agregacoes/pib-top-municipios` | Municípios com maior PIB |
| GET | `/agregacoes/pib-por-regiao` | PIB agregado por região |
| GET | `/agregacoes/municipio-completo/{codigo_ibge}` | Dados reunidos de um município |

### Outros

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/` | Mensagem de boas-vindas e links da documentação |
| GET | `/health` | Status da API e da conexão com o MongoDB |

Os endpoints de listagem aceitam `skip`, `limit` (1 a 100) e `sort`. Exemplo:

```
GET /populacao/?municipio_id=2311306&ano_inicio=2015&sort=-ano&limit=10
```

## Recursos do MongoDB utilizados

| Recurso | Onde é usado |
|---------|--------------|
| `insert_one()` / `insert_many()` | Rotas POST e script de ETL |
| `find()` / `find_one()` | Rotas GET de listagem e detalhe |
| `update_one()` / `update_many()` | Rotas PUT e `PATCH /populacao/lote` |
| `delete_one()` / `delete_many()` | Rotas DELETE e `DELETE /populacao/lote` |
| `$gt`, `$gte`, `$lt`, `$lte`, `$ne`, `$in` | Filtros por faixa de população, intervalo de anos, ano ignorado e UF |
| `$and` / `$or` | Filtros combinados da população (`ano_ou_1` e `ano_ou_2`) |
| `$regex` | Busca por nome de município e por classificação do IDHM |
| `sort()`, `skip()`, `limit()` | Paginação, ordenação e rankings |
| `aggregate()` com `$match`, `$group`, `$sort`, `$project` | Rotas de `/agregacoes` |
| `$lookup` | Município completo, série histórica, top municípios e média de PIB por estado |
| Índices | `(municipio_id, ano)` em populacao, pib e idhm; `uf_id` em municipios |

## Tratamento de erros e logging

Todos os erros retornam um JSON padronizado:

```json
{
  "erro": {
    "codigo": 400,
    "mensagem": "Código IBGE de município inválido: '123'. Deve conter exatamente 7 dígitos numéricos."
  }
}
```

A API retorna 400 para parâmetros inválidos, 404 para registros não encontrados, 422 para corpo da requisição inválido e 503 quando o MongoDB está indisponível. Os logs registram cada requisição com o tempo de resposta, além das operações e falhas, com o nível definido em `LOG_LEVEL`.

## Exemplos de consultas

Os valores abaixo são ilustrativos e podem variar conforme a data em que o ETL foi executado.

### Buscar municípios do Ceará pelo nome ($regex)

```
GET /municipios/?uf_id=23&nome=quixa
```

```json
[
  {
    "codigo_ibge": "2311306",
    "nome": "Quixadá",
    "uf_id": "23",
    "mesorregiao": "Sertões Cearenses",
    "microrregiao": "Sertão de Quixeramobim"
  }
]
```

### População de um município em um intervalo de anos ($gte / $lte)

```
GET /populacao/?municipio_id=2311306&ano_inicio=2020&ano_fim=2026&sort=-ano
```

```json
[
  {
    "_id": "6650a1...",
    "municipio_id": "2311306",
    "ano": 2026,
    "populacao_estimada": 89190,
    "fonte": "IBGE — Estimativas"
  }
]
```

### Municípios mais populosos ($group + $lookup)

```
GET /agregacoes/top-municipios-populosos?limite=3
```

```json
[
  { "municipio_id": "3550308", "nome": "São Paulo", "uf": "35", "populacao": 11900000, "ano": 2026 },
  { "municipio_id": "3304557", "nome": "Rio de Janeiro", "uf": "33", "populacao": 6700000, "ano": 2026 },
  { "municipio_id": "5300108", "nome": "Brasília", "uf": "53", "populacao": 2900000, "ano": 2026 }
]
```

### Média do PIB por estado ($lookup + $group + $avg)

```
GET /agregacoes/media-pib-por-estado?ano=2023
```

```json
[
  {
    "codigo_uf": "35",
    "estado": "São Paulo",
    "sigla": "SP",
    "regiao": "Sudeste",
    "media_pib": 5000000.0,
    "total_pib": 3200000000.0,
    "quantidade_registros": 645
  }
]
```

### Município completo ($lookup entre as 5 coleções)

```
GET /agregacoes/municipio-completo/2311306
```

Retorna os dados do município junto com o estado, a série de população, o PIB e o IDHM, por exemplo o PIB de Quixadá em 2023 de R$ 1.424.438 mil.

### Gráfico da evolução populacional

```
GET /agregacoes/grafico-populacao/2311306
```

Retorna uma imagem PNG com a série histórica da população do município, gerada com Matplotlib.

## Testes

```bash
pip install pytest
pytest
```

Os testes cobrem os modelos, os validadores, as dependências de paginação e os utilitários de serialização.

## Equipe

- Agenor
- Atila
- Pedro