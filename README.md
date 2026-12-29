# fraud-risk-system
fraud risk system
'''text
fraud-risk-system/
├── docker-compose.yml
├── .env.example
├── README.md
├── docs/
│   └── architecture.md
├── db/
│   └── init.sql
├── java-gateway/
│   ├── pom.xml
│   ├── Dockerfile
│   └── src/
│       ├── main/
│       │   ├── java/com/fraudrisk/gateway/
│       │   │   ├── GatewayApplication.java
│       │   │   ├── config/
│       │   │   │   ├── HttpClientConfig.java
│       │   │   │   └── RateLimitConfig.java
│       │   │   ├── controller/
│       │   │   │   └── TransactionController.java
│       │   │   ├── dto/
│       │   │   │   ├── TransactionRequest.java
│       │   │   │   ├── TransactionResponse.java
│       │   │   │   ├── ScorerRequest.java
│       │   │   │   └── ScorerResponse.java
│       │   │   ├── model/
│       │   │   │   ├── TransactionRecord.java
│       │   │   │   └── RiskAuditLog.java
│       │   │   ├── repository/
│       │   │   │   ├── TransactionRepository.java
│       │   │   │   └── RiskAuditLogRepository.java
│       │   │   ├── service/
│       │   │   │   ├── TransactionService.java
│       │   │   │   ├── IdempotencyService.java
│       │   │   │   └── PythonScorerClient.java
│       │   │   └── exception/
│       │   │       └── GlobalExceptionHandler.java
│       │   └── resources/
│       │       └── application.yml
│       └── test/
│           └── java/com/fraudrisk/gateway/
│               └── TransactionServiceTest.java
├── python-scorer/
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── schemas.py
│   │   ├── model_loader.py
│   │   ├── features.py
│   │   └── explainer.py
│   ├── training/
│   │   ├── train_xgb.py
│   │   ├── evaluate.py
│   │   └── artifacts/
│   │       ├── model.json
│   │       └── feature_config.json
│   └── tests/
│       └── test_score_api.py
└── load-test/
    └── sample_requests.json

    '''
