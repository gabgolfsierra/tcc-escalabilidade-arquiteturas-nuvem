import http from "k6/http";
import { sleep, check, group } from "k6";

// Perfil bancario: 50 VUs continuos, mix de leitura e escrita
export const options = {
  stages: [
    { duration: "30s", target: 50 },
    { duration: "3m",  target: 50 },
    { duration: "30s", target: 0  },
  ],
  thresholds: {
    http_req_duration: ["p(95)<1500"],
    http_req_failed:   ["rate<0.05"],
  },
  summaryTrendStats: ["avg", "min", "med", "max", "p(90)", "p(95)", "p(99)"],
};

const BASE_URL = "http://localhost:8000";

export default function () {
  // 70% leitura, 30% escrita - tipico de sistema bancario
  const acao = Math.random();

  if (acao < 0.4) {
    http.get(`${BASE_URL}/pedidos`);
  } else if (acao < 0.7) {
    http.get(`${BASE_URL}/pagamentos`);
  } else if (acao < 0.85) {
    http.post(`${BASE_URL}/pagamentos`);
  } else {
    http.post(`${BASE_URL}/pedidos`);
  }

  sleep(1);
}
