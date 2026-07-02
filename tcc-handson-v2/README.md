# TCC - Experimento v2 (Triplicata com carga real)

## Mudanças em relação à v1

| Aspecto | v1 | v2 |
|---|---|---|
| Carga na aplicação | `sleep` aleatório | Hash SHA-256 iterativo, ordenação, serialização |
| VUs no bancário | 20 | 50 |
| VUs no telecom | 50 | 150 |
| VUs no e-commerce | 150 | 400 |
| Recursos por arquitetura | 2 CPUs, 512MB | Distribuição equilibrada (2 CPUs totais) |
| Execuções por cenário | 1 | 3 (triplicata) |
| Coleta de CPU/memória | Não | Sim (via cAdvisor + Prometheus) |
| Análise estatística | Descritiva | Kruskal-Wallis + descritiva |

## Estrutura

```
tcc-handson-v2/
├── monolito-vertical/     1 instância, 2 CPUs, 1GB
├── monolito-horizontal/   3 réplicas, 0,66 CPU + 340MB cada
├── microservicos/         pedidos/pagamentos (2x cada, 0,4 CPU) + notificações (2x, 0,2 CPU)
├── monitoring/            Prometheus + Grafana + cAdvisor
├── scripts/
│   ├── rodar_triplicata.ps1      orquestra 9 execuções de uma arquitetura
│   └── analisar_resultados_v2.py análise estatística + gráficos
└── resultados/            saída de todas as 27 execuções
```

## Execução automatizada

### Passo 1 - Monolito vertical (≈30 min)

```powershell
cd tcc-handson-v2\monolito-vertical
docker compose up --build -d
# aguardar ~40s para todos os containers subirem
docker ps
# rodar a triplicata automatizada
..\scripts\rodar_triplicata.ps1 -Arquitetura "monolito-vertical"
# ao terminar
docker compose down
```

### Passo 2 - Monolito horizontal (≈30 min)

```powershell
cd ..\monolito-horizontal
docker compose up --build -d
docker ps
..\scripts\rodar_triplicata.ps1 -Arquitetura "monolito-horizontal"
docker compose down
```

### Passo 3 - Microsserviços (≈30 min)

```powershell
cd ..\microservicos
docker compose up --build -d
docker ps
..\scripts\rodar_triplicata.ps1 -Arquitetura "microservicos"
docker compose down
```

### Passo 4 - Análise estatística

```powershell
cd ..\scripts
pip install numpy matplotlib scipy
python analisar_resultados_v2.py
```

Saída em `tcc-handson-v2/graficos/`:
- 8 gráficos PNG em 300 DPI prontos para LaTeX
- `resultados_estatistica.csv` com média e desvio padrão por cenário
- `kruskal_wallis.csv` com resultado do teste estatístico

## O que cada execução gera

Para cada uma das 27 execuções, três arquivos são salvos em `resultados/`:

```
mv_bancario_r1.json           dados brutos do k6 (séries temporais)
mv_bancario_r1_summary.json   resumo agregado com métricas
mv_bancario_r1_metricas.json  séries de CPU e memória do Prometheus
```

Prefixos: `mv` (Monolito Vertical), `mh` (Monolito Horizontal), `ms` (Microsserviços).
Sufixos: `_r1`, `_r2`, `_r3` (cada uma das três repetições).

## Verificação durante a execução

Enquanto o script roda, você pode acompanhar em tempo real:
- Prometheus: http://localhost:9090 (verificar que cAdvisor aparece como UP)
- Grafana: http://localhost:3000 (admin/admin)
- cAdvisor: http://localhost:8080

## Tempo total estimado

- Triplicata monolito vertical: ~30 min
- Triplicata monolito horizontal: ~30 min
- Triplicata microsserviços: ~30 min
- Build inicial (uma vez por arquitetura): +5 min
- **Total: ~2h de execução**, podendo ser deixado rodando em background
