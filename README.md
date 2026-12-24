# GitPulse

**Seu histórico Git, contado de um jeito mais visual.**

GitPulse é uma ferramenta de linha de comando que transforma os commits de um repositório local em um relatório HTML interativo: mapa de atividade, sequências de dias, ritmo mensal, colaboradores e commits recentes. O arquivo é independente, responsivo e funciona offline.

> **Privacidade por padrão:** o GitPulse consulta o Git instalado na sua máquina. Não usa API, token, dependências de terceiros nem conexão de rede; e não inclui e-mails dos autores no relatório.

## Pré-requisitos

- Python 3.10 ou superior
- Git instalado

Não é preciso instalar pacotes Python.

## Comece em 30 segundos

Experimente com commits fictícios, mesmo sem estar dentro de um repositório:

```bash
python3 -m gitpulse --demo --output demo.html
```

Abra `demo.html` no navegador. Para analisar um repositório de verdade:

```bash
python3 -m gitpulse --repo ~/caminho/do/projeto --output relatorio.html
```

Ou entre na pasta do repositório e execute `python3 -m gitpulse`. O padrão analisa os últimos 365 dias e grava `gitpulse-report.html` na pasta atual.

## Opções

```text
--repo CAMINHO       repositório Git (padrão: pasta atual)
--year ANO           analisa um ano civil específico
--author TEXTO       filtra pelo nome ou e-mail do autor
--output ARQUIVO     destino do HTML
--lang pt-BR|en      idioma do relatório (padrão: pt-BR)
--demo               usa um conjunto de dados fictício
```

Exemplos:

```bash
# Visão do ano passado
python3 -m gitpulse --year 2025 --output 2025.html

# Apenas seus próprios commits; o endereço é usado só no filtro local
python3 -m gitpulse --author "vinicius@example.com" --output minha-atividade.html

# Relatório em inglês para compartilhar
python3 -m gitpulse --lang en --output report.html
```

Uma prévia com dados **inteiramente fictícios** está em [`docs/demo.html`](docs/demo.html).

## O que o relatório mostra

- **Mapa de atividade diário** com intensidade proporcional a commits.
- **Resumo** de commits, dias ativos, sequência atual e melhor sequência.
- **Ritmo mensal**, para comparar períodos de maior e menor atividade.
- **Colaboradores** mais ativos e uma lista dos commits recentes.
- **Filtro por ano e autor**, com interface em português ou inglês.

## Como funciona

O GitPulse chama `git log` localmente e lê data de autoria, nome, e-mail, hash curto e assunto do commit. Datas e atividades são resumidas em Python; o relatório é HTML/CSS puro, sem bibliotecas remotas. O e-mail fica apenas na memória durante a filtragem e não é gravado no arquivo. Se compartilhar o HTML, revise nomes e mensagens de commit antes.

O cálculo usa **data de autoria** do commit. Datas de autoria podem ser diferentes das datas de contribuição exibidas pelo GitHub, que aplica regras próprias e considera fatores como branch padrão e endereço de e-mail associado à conta.

## Desenvolvimento

```bash
python3 -m unittest discover -s tests -v
python3 -m gitpulse --demo --output /tmp/gitpulse-demo.html
```

## Licença

MIT — consulte [`LICENSE`](LICENSE).
