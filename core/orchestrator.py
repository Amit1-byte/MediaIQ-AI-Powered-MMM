from agents.data_agent import DataAgent
from agents.model_agent import ModelAgent
from agents.insight_agent import InsightAgent

class MediaIQ:

    def __init__(self):

        self.data_agent = DataAgent()
        self.model_agent = ModelAgent()
        self.insight_agent = InsightAgent()

    def prepare_data(self):

        return self.data_agent.run()

    def build_model(self, brand):

        return self.model_agent.run_model(brand)

    def ask_question(self, question):

        return self.insight_agent.answer(question)
