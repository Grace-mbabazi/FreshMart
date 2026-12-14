
pipeline {
    agent any

    stages {

        stage('Automated Tests') {
            steps {
                bat 'docker run --rm -e DATABASE_URL=postgresql://freshmart_test:test_password_123@host.docker.internal:5433/freshmart_test -v "%CD%:/workspace" -w /workspace python:3.11-slim sh -c "pip install --no-cache-dir -r requirements-test.txt && python -m pytest tests/ -v"'
            }
        }

        stage('SAST Security Scan') {
            steps {
                bat 'docker run --rm -v "%CD%:/workspace" -w /workspace python:3.11-slim sh -c "pip install --no-cache-dir bandit==1.9.4 && bandit -r app -f txt --exit-zero"'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat 'docker build -t freshmart-web:latest .'
            }
        }

        stage('Deploy FreshMart') {
            steps {
                bat '"C:\\Users\\mbaba\\AppData\\Local\\Programs\\DockerDesktop\\resources\\cli-plugins\\docker-compose.exe" -p freshmart up -d --no-deps --build web'
            }
        }
    }

    post {
        success {
            echo 'FreshMart tests passed, SAST scan completed, Docker image built, and application deployed successfully!'
        }

        failure {
            echo 'FreshMart pipeline failed. Check the console output.'
        }
    }
}
