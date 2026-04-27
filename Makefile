LIBRARY_PATH=${FREITEST_PATH}/data/cell-libraries/generic/generic_synthesis.lib
SCRIPT_PATH=${FREITEST_PATH}/scripts/generators

.PHONY: rsn-component-synthesis

all:
	echo "rsn-component-synthesis: Synthesize RSN components for generic cell library"

rsn-component-synthesis:
	mkdir -p rsn_synth;
	rm -rf rsn_synth/*.sv rsn_synth/*.yosys; true

	python3 -m venv .venv
	. .venv/bin/activate && python3 -m pip install -r requirements.txt
	for component in jtag_tap test_data_register sib_mux_post boundary_scan_flipflop internal_scan_flipflop; do \
		. .venv/bin/activate && python3 ${SCRIPT_PATH}/generate_yosys.py \
			--top-module $${component} \
			--input-path rsn_components/$${component}_impl.sv \
			--input-path rsn_wrapper/$${component}.sv \
			--output-circuit-path rsn_synth/$${component}_synth.sv \
			--output-script-path rsn_synth/$${component}_synth.yosys \
			--library-path ${LIBRARY_PATH} \
			--execute > rsn_synth/$${component}_synth.log; \
	done
