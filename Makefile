build-DepsLayer:
	mkdir -p "$(ARTIFACTS_DIR)/python"
	temp_requirements=$(mktemp)
	poetry export --without dev,quantitative --without-hashes --format=requirements.txt > "$temp_requirements"
	pip3 install -t "$(ARTIFACTS_DIR)/python" -r "$temp_requirements"
	rm "$temp_requirements"

