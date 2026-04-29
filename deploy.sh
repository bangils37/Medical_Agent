#!/bin/bash

# Exit script if any command fails
set -e

# Variables
REPO_PATH="~/Jini_AI_Agent_Backend"                # Đường dẫn repo
DOCKER_COMPOSE_FILE="docker-compose.yml"      # File docker-compose
DOCKER_NETWORK="jini_network"                 # Tên mạng Docker
GIT_REPO="github.com/cuongnguyengit/Jini_AI_Agent_Backend.git" # Đường dẫn HTTPS Git của bạn
GIT_TOKEN="<your_git_personal_access_token>"  # Token Git cá nhân
BRANCH="master"                                # Branch repository cần pull

# Help function
function usage() {
  echo "Usage: $0 {start|stop|restart|network}"
  exit 1
}

# Ensure the Docker network exists
function create_network() {
  if ! docker network ls | grep -q $DOCKER_NETWORK; then
    echo "🌐 Creating Docker network: $DOCKER_NETWORK"
    docker network create --driver bridge $DOCKER_NETWORK
    echo "✅ Docker network created."
  else
    echo "🌐 Docker network: $DOCKER_NETWORK already exists."
  fi
}

# Clone or update the repository
function update_repo() {
  if [ ! -d "$REPO_PATH" ]; then
    echo "📂 Cloning repository..."
    git clone https://${GIT_TOKEN}@${GIT_REPO} $REPO_PATH
  fi

  echo "📥 Pulling latest code from branch ${BRANCH}..."
  cd $REPO_PATH
  git pull origin $BRANCH
}

# Start services
function start_services() {
  update_repo
  echo "🔨 Rebuilding Docker images..."
  docker-compose -f $DOCKER_COMPOSE_FILE build

  echo "🚀 Starting services..."
  docker-compose -f $DOCKER_COMPOSE_FILE up -d --force-recreate

  echo "✅ All services are up and running!"
}

# Stop services
function stop_services() {
  echo "🛑 Stopping services..."
  docker-compose -f $DOCKER_COMPOSE_FILE down
  echo "✅ All services have been stopped."
}

# Restart services
function restart_services() {
  stop_services
  start_services
}

# Main logic
if [ $# -ne 1 ]; then
  usage
fi

ACTION=$1

case "$ACTION" in
  start)
    create_network
    start_services
    ;;
  stop)
    stop_services
    ;;
  restart)
    create_network
    restart_services
    ;;
  network)
    create_network
    ;;
  *)
    usage
    ;;
esac