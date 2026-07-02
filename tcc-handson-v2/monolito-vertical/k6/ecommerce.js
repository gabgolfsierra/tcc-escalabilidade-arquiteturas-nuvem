import http from "k6/http";
import { sleep, check } from "k6";

// Perfil e-commerce: pico abrupto e brutal - flash sale
export const options = {
  stages: [
    { duration: "15s", target: 20  },
    { duration: "10s", target: 400 },
    { duration: "1m30s", target: 400 },
    { duration: "15s", target: 30  },
    { duration: "30s", target: 30  },
    { duration: "20s", target: 0   },
  ],
  thresholds: {
    http_req_duration: ["p(95)<5000"],
    http_req_failed:   ["rate<0.10"],
  },
  summaryTrendStats: ["avg", "min", "med", "max", "p(90)", "p(95)", "p(99)"],
};

const BASE_URL = "http://localhost:8000";

export default function () {
  // E-commerce: muitos pedidos, pagamentos e notificacoes
  const acao = Math.random();

  if (acao < 0.3) {
    http.get(`${BASE_URL}/pedidos`);
  } else if (acao < 0.55) {
    http.post(`${BASE_URL}/pedidos`);
  } else if (acao < 0.75) {
    http.post(`${BASE_URL}/pagamentos`);
  } else if (acao < 0.9) {
    http.post(`${BASE_URL}/notificacoes`);
  } else {
    http.get(`${BASE_URL}/pagamentos`);
  }

  sleep(0.2);
}
