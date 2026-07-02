import http from "k6/http";
import { sleep, check } from "k6";

// Perfil telecom: pico no horario comercial com queda fora dele
export const options = {
  stages: [
    { duration: "20s", target: 10  },
    { duration: "30s", target: 150 },
    { duration: "1m30s", target: 150 },
    { duration: "30s", target: 30  },
    { duration: "20s", target: 10  },
    { duration: "20s", target: 0   },
  ],
  thresholds: {
    http_req_duration: ["p(95)<2500"],
    http_req_failed:   ["rate<0.05"],
  },
  summaryTrendStats: ["avg", "min", "med", "max", "p(90)", "p(95)", "p(99)"],
};

const BASE_URL = "http://localhost:8000";

export default function () {
  // Mix de operacoes tipico de operadora telecom
  const acao = Math.random();

  if (acao < 0.35) {
    http.get(`${BASE_URL}/notificacoes`);
  } else if (acao < 0.55) {
    http.get(`${BASE_URL}/pedidos`);
  } else if (acao < 0.75) {
    http.post(`${BASE_URL}/notificacoes`);
  } else if (acao < 0.9) {
    http.post(`${BASE_URL}/pagamentos`);
  } else {
    http.post(`${BASE_URL}/pedidos`);
  }

  sleep(0.5);
}
