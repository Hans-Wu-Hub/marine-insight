FROM maven:3.9-eclipse-temurin-17 AS builder
WORKDIR /build
COPY java-backend/pom.xml ./pom.xml
RUN mvn -q -DskipTests dependency:go-offline
COPY java-backend/src ./src
RUN mvn -q -DskipTests package

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=builder /build/target/marine-insight-java.jar /app/marine-insight-java.jar
COPY index.html app.js styles.css /app/
COPY data /app/data
ENV PORT=4173
ENV MARINE_PROJECT_ROOT=/app
EXPOSE 4173
CMD ["java", "-Dfile.encoding=UTF-8", "-jar", "/app/marine-insight-java.jar"]
