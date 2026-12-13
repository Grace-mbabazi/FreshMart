
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                git branch: 'main',
                    url: 'https://github.com/Grace-mbabazi/FreshMart.git'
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
            echo 'FreshMart Docker image built successfully!'
        }
        failure {
            echo 'FreshMart pipeline failed. Check the console output.'
        }
    }
}
