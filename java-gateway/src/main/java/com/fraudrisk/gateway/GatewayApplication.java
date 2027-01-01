package com.fraudrisk.gateway;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;

public class GatewayApplication {
    private static final String SCORER_URL =
            System.getenv().getOrDefault("SCORER_BASE_URL", "http://127.0.0.1:8000") + "/score";
    private static final int TIMEOUT_MS =
            Integer.parseInt(System.getenv().getOrDefault("SCORER_TIMEOUT_MS", "800"));
    private static final Path STORE_FILE = Path.of("db", "transactions_store.tsv");
    private static final Map<String, String> IDEMPOTENCY_STORE = new ConcurrentHashMap<>();
    private static final HttpClient HTTP = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(Duration.ofMillis(TIMEOUT_MS))
            .build();

    public static void main(String[] args) throws Exception {
        loadStore();
        HttpServer server = HttpServer.create(new InetSocketAddress(8081), 0);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/health", ex -> sendJson(ex, 200, "{\"status\":\"ok\",\"service\":\"java-gateway\"}"));
        server.createContext("/api/v1/transactions", GatewayApplication::handleTransaction);
        server.start();
        System.out.println("java-gateway running on http://localhost:8081 -> scorer: " + SCORER_URL);
    }

    private static void handleTransaction(HttpExchange ex) throws IOException {
        if (!"POST".equalsIgnoreCase(ex.getRequestMethod())) {
            sendJson(ex, 405, "{\"error\":\"Method Not Allowed\"}");
            return;
        }
        String idemKey = ex.getRequestHeaders().getFirst("Idempotency-Key");
        if (idemKey == null || idemKey.isBlank()) {
            sendJson(ex, 400, "{\"error\":\"Missing Idempotency-Key header\"}");
            return;
        }
        idemKey = idemKey.trim();

        String cached = IDEMPOTENCY_STORE.get(idemKey);
        if (cached != null) {
            sendJson(ex, 200, cached);
            return;
        }

        String body = new String(ex.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
        String amount = findValue(body, "amount", "100");
        String category = stripQuotes(findValue(body, "merchantCategory", "p2p_transfer"));
        String country = stripQuotes(findValue(body, "country", "IN"));
        int deviceAge = (int) Double.parseDouble(findValue(body, "deviceAgeDays", "0"));
        int txCount1h = (int) Double.parseDouble(findValue(body, "txCount1h", "0"));

        String scorerPayload = String.format(
                "{\"amount\":%s,\"merchant_category\":\"%s\",\"country\":\"%s\",\"device_age_days\":%d,\"tx_count_1h\":%d}",
                amount, escape(category), escape(country), deviceAge, txCount1h
        );

        String gatewayResponse;
        try {
            HttpRequest req = HttpRequest.newBuilder()
                    .uri(URI.create(SCORER_URL))
                    .timeout(Duration.ofMillis(TIMEOUT_MS))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(scorerPayload))
                    .build();
            HttpResponse<String> resp = HTTP.send(req, HttpResponse.BodyHandlers.ofString());
            if (resp.statusCode() >= 200 && resp.statusCode() < 300) {
                String sb = resp.body();
                String riskScore = findValue(sb, "risk_score", "0.5");
                String decision = stripQuotes(findValue(sb, "decision", "REVIEW"));
                String modelVersion = stripQuotes(findValue(sb, "model_version", "xgb-inr-v1"));
                String reasons = findArray(sb, "reasons");
                gatewayResponse = String.format(
                        "{\"idempotencyKey\":\"%s\",\"riskScore\":%s,\"decision\":\"%s\",\"modelVersion\":\"%s\",\"reasons\":%s}",
                        escape(idemKey), riskScore, escape(decision), escape(modelVersion), reasons
                );
            } else {
                System.out.println("SCORER ERROR " + resp.statusCode() + " payload=" + scorerPayload + " resp=" + resp.body());
                gatewayResponse = fallbackReview(idemKey, "scorer_http_" + resp.statusCode());
            }
        } catch (Exception e) {
            gatewayResponse = fallbackReview(idemKey, "scorer_timeout_fallback");
        }

        IDEMPOTENCY_STORE.putIfAbsent(idemKey, gatewayResponse);
        saveEntry(idemKey, gatewayResponse);
        sendJson(ex, 200, gatewayResponse);
    }

    private static String findValue(String json, String key, String def) {
        String token = "\"" + key + "\"";
        int idx = json.indexOf(token);
        if (idx < 0) return def;
        int colon = json.indexOf(':', idx + token.length());
        if (colon < 0) return def;
        int start = colon + 1;
        while (start < json.length() && Character.isWhitespace(json.charAt(start))) start++;
        if (start >= json.length()) return def;
        if (json.charAt(start) == '"') {
            int end = json.indexOf('"', start + 1);
            return end > start ? json.substring(start, end + 1) : def;
        }
        int end = start;
        while (end < json.length() && ",}] \r\n\t".indexOf(json.charAt(end)) < 0) end++;
        return end > start ? json.substring(start, end) : def;
    }

    private static String findArray(String json, String key) {
        String token = "\"" + key + "\"";
        int idx = json.indexOf(token);
        if (idx < 0) return "[]";
        int open = json.indexOf('[', idx + token.length());
        int close = json.indexOf(']', open + 1);
        return (open >= 0 && close > open) ? json.substring(open, close + 1) : "[]";
    }

    private static String stripQuotes(String s) {
        if (s.length() >= 2 && s.startsWith("\"") && s.endsWith("\"")) {
            return s.substring(1, s.length() - 1);
        }
        return s;
    }

    private static String fallbackReview(String idemKey, String reason) {
        return String.format(
                "{\"idempotencyKey\":\"%s\",\"riskScore\":0.5,\"decision\":\"REVIEW\",\"modelVersion\":\"fallback\",\"reasons\":[\"%s\"]}",
                escape(idemKey), escape(reason)
        );
    }

    private static void loadStore() throws IOException {
        if (!Files.exists(STORE_FILE)) return;
        for (String line : Files.readAllLines(STORE_FILE, StandardCharsets.UTF_8)) {
            int tab = line.indexOf('\t');
            if (tab > 0) IDEMPOTENCY_STORE.put(line.substring(0, tab), line.substring(tab + 1));
        }
    }

    private static synchronized void saveEntry(String key, String json) {
        try {
            Files.createDirectories(STORE_FILE.getParent());
            Files.writeString(
                    STORE_FILE,
                    key + "\t" + json + System.lineSeparator(),
                    StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE,
                    StandardOpenOption.APPEND
            );
        } catch (IOException ignored) {
        }
    }

    private static String escape(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    private static void sendJson(HttpExchange ex, int status, String json) throws IOException {
        byte[] bytes = json.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().set("Content-Type", "application/json");
        ex.sendResponseHeaders(status, bytes.length);
        ex.getResponseBody().write(bytes);
        ex.close();
    }
}