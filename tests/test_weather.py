from fugleramme import weather


def test_cpu_temperature_reads_birdnet_go_celsius_field():
    class Source:
        def request(self, path):
            assert path == "/system/temperature/cpu"
            return (
                200,
                {},
                b'{"celsius":31.45,"is_available":true,"message":"CPU temperature retrieved successfully."}',
            )

    assert weather._cpu_temperature(Source()) == 31.45
