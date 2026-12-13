
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/Grace-mbabazi/FreshMart.git'
            }
        }

        stage('Install Test Dependencies') {
            steps {
                bat 'python -m pip install -r requirements-test.txt'
            }
        }

        stage('Automated Tests') {
            steps {
                bat 'python -m pytest tests/ -v'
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
            echo 'FreshMart tests passed and Docker image built successfully!'
        }
        failure {
            echo 'FreshMart pipeline failed. Check the console output.'
        }
    }
}
