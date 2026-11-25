# Linux Web Server — Week 5

## Local AI chat with CI/CD

This project runs an AI chat application on my CSC cPouta Ubuntu server.

## Technologies

- Python Flask and Gunicorn
- Ollama with Qwen 2.5 (0.5B)
- MariaDB for conversation history
- Nginx reverse proxy
- Github actions for automated testing and deployment

## Chat URLs

- http://193.166.24.178/week5/

## CI/CD

Every push and pull request runs Ruff and automated Python tests.

Successful pushes to the main branch will automatically deploy the application to server A.

## Security

Application passwords and SSH private keys are stored outside this repository.
