# Escalabilidade e eficiência no consumo de recursos em arquiteturas de sistemas em nuvem

Artefato experimental do Trabalho de Conclusão de Curso apresentado ao Bacharelado em Sistemas de Informação do CEFET-RJ. O projeto reúne os scripts, os cenários de carga e as rotinas de análise usados para comparar três arquiteturas de aplicação em nuvem sob perfis de carga distintos, com avaliação estatística das métricas coletadas.

## Sobre a pesquisa

O estudo investiga em que medida a escolha entre monólito vertical, monólito horizontal e microsserviços afeta latência, vazão e consumo de recursos quando o mesmo domínio de negócio é submetido a cargas com perfis diferentes. A abordagem adotada é a simulação controlada, complementada por revisão de literatura, e as diferenças entre grupos são avaliadas com o teste não paramétrico de Kruskal-Wallis.

- **Autor:** Gabriel Gusmão Santino
- **Orientador:** Prof. Sildenir Alves Ribeiro
- **Instituição:** CEFET-RJ, Bacharelado em Sistemas de Informação
- **Ano de defesa:** 2026

## Arquiteturas avaliadas

| Arquitetura | Descrição resumida |
|---|---|
| Monólito vertical | Instância única com escalonamento por aumento de recursos |
| Monólito horizontal | Réplicas do mesmo monólito atrás de um balanceador Nginx |
| Microsserviços | Serviços independentes, comunicação por HTTP, roteamento via Nginx |

## Perfis de carga

Cada perfil foi definido a partir de características reais do respectivo setor e executado em três repetições por combinação arquitetura x perfil, totalizando 27 execuções.

| Perfil | Usuários virtuais | Padrão de carga |
|---|---|---|
| Bancário | 50 | Carga estável e sustentada |
| Telecom | 150 | Carga intermediária com variação moderada |
| E-commerce | 400 | Pico abrupto seguido de sustentação |

## Stack técnica

- **Aplicações:** Python, FastAPI
- **Orquestração local:** Docker Compose
- **Balanceamento:** Nginx
- **Geração de carga:** k6
- **Coleta de métricas:** `docker stats` exportado para CSV
- **Análise estatística:** NumPy, SciPy (`scipy.stats.kruskal`)
- **Visualização:** Matplotlib

## Estrutura do repositório

```
.
├── apps/                # Códigos das três arquiteturas (FastAPI)
├── infra/               # docker-compose e configuração do Nginx
├── load/                # Scripts k6 por perfil de carga
├── metrics/             # Coleta e consolidação dos CSVs de docker stats
├── analysis/            # Rotinas de Kruskal-Wallis e geração de gráficos
├── results/             # Saídas brutas e figuras utilizadas no TCC
└── README.md
```

Ajuste os nomes das pastas conforme o layout real do seu projeto.

## Pré-requisitos

- Docker Engine e Docker Compose
- Python 3.11 ou superior
- k6
- Sistema com recursos suficientes para sustentar 400 VUs durante o cenário de e-commerce

## Como reproduzir os experimentos

1. Suba a arquitetura desejada:
   ```bash
   docker compose -f infra/compose.<arquitetura>.yml up -d
   ```
2. Execute o cenário de carga correspondente:
   ```bash
   k6 run load/<perfil>.js
   ```
3. Colete as métricas de recursos durante a execução:
   ```bash
   ./metrics/collect.sh > results/<arquitetura>_<perfil>_<execucao>.csv
   ```
4. Após concluir as três repetições de cada combinação, rode a análise:
   ```bash
   python analysis/run_kruskal.py
   python analysis/plot_all.py
   ```

## Principais resultados

- Nenhuma arquitetura mostrou superioridade universal.
- Diferenças estatisticamente significativas surgiram apenas no perfil de e-commerce, com rejeição de H0 em latência p95 e uso de CPU (p = 0,027).
- No pico abrupto, o monólito horizontal apresentou o melhor desempenho em latência média e vazão.
- Microsserviços obtiveram maior eficiência de CPU, mas a pior latência de cauda, com p95 aproximadamente três vezes maior que a do monólito horizontal.
- Todas as 27 execuções finalizaram com 0% de falha.

## Limitações conhecidas

O ambiente de execução é local, baseado em Docker Compose, o que restringe a generalização dos resultados para provedores de nuvem pública. Prometheus, Grafana e cAdvisor foram considerados na fase de projeto, mas descartados por incompatibilidade com o WSL2 no ambiente utilizado; a coleta ficou a cargo do `docker stats` exportado para CSV.

## Como citar

```
SANTINO, Gabriel Gusmão. Escalabilidade e eficiência no consumo de recursos
em arquiteturas de sistemas em nuvem. Trabalho de Conclusão de Curso
(Bacharelado em Sistemas de Informação) — CEFET-RJ, Rio de Janeiro, 2026.
```

## Licença

Sugestão: MIT para o código e CC BY 4.0 para textos e figuras. Ajuste conforme sua preferência antes de tornar o repositório público.
