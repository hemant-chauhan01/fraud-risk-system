FROM eclipse-temurin:21-jdk-alpine AS build
WORKDIR /src
COPY src/main/java/com/fraudrisk/gateway/GatewayApplication.java .
RUN javac -d /out GatewayApplication.java

FROM eclipse-temurin:21-jre-alpine
WORKDIR /app
COPY --from=build /out /app/out
EXPOSE 8081
CMD ["java", "-cp", "/app/out", "com.fraudrisk.gateway.GatewayApplication"]