# statistics_manager.py

class StatisticsManager:

    def __init__(self):

        self.reset()

    def reset(self):

        self.total_parts = 0

        self.pass_count = 0

        self.fail_count = 0

        self.total_cycle_time = 0

    def add_result(
            self,
            passed,
            cycle_time
    ):

        self.total_parts += 1

        self.total_cycle_time += cycle_time

        if passed:

            self.pass_count += 1

        else:

            self.fail_count += 1

    def average_cycle_time(self):

        if self.total_parts == 0:

            return 0

        return self.total_cycle_time / self.total_parts

    def yield_percent(self):

        if self.total_parts == 0:

            return 0

        return (
            self.pass_count /
            self.total_parts
        ) * 100