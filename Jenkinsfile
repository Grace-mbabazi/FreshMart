
pipeline {
    agent any

    stages {

        stage('Automated Tests') {
            steps {
                bat 'docker run --rm -e DATABASE_URL=postgresql://freshmart_test:test_password_123@host.docker.internal:5433/freshmart_test -v "%CD%:/workspace" -w /workspace python:3.11-slim sh -c "pip install --no-cache-dir -r requirements-test.txt && python -m pytest tests/ -v"'
            }
        }

        stage('Build Docker Image') {
            steps {
                bat 'docker build -t freshmart-web:latest .'
            }
        }
    }

    post {
        success {
            echo 'FreshMart automated tests passed and Docker image built successfully!'
        }

        failure {
            echo 'FreshMart pipeline failed. Check the console output.'
        }
    }
}
