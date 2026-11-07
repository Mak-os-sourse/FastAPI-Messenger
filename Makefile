docker:
	sudo systemctl start docker
	sudo docker-compose up -d

docker-test:
	sudo systemctl start docker
	sudo docker-compose -f docker-compose-test.yml up -d

run:
	uv run src/app/main.py

debug:
	TEST=true uv run src/app/main.py

worker:
	uv run taskiq worker src.app.tasks:broker 