import random

class Person:
    def __init__(self, agent_id):
        self.agent_id = agent_id
        self.type = self.assign_type()
        self.attributes = self.assign_attributes()

    def assign_type(self):
        # 60% Tourists, 40% Locals (Approximation for S. Florida coastal areas)
        return random.choices(['Tourist', 'Local'], weights=[0.6, 0.4])[0]

    def assign_attributes(self):
        if self.type == 'Tourist':
            return {
                'price_sensitivity': random.uniform(0.1, 0.4), # Willing to spend
                'time_sensitivity': random.uniform(0.6, 0.9), # Hates wasting vacation time
                'experience_interest': random.uniform(0.5, 1.0), # High interest in fun
                'group_size': random.choice([1, 2, 4]), # Couples or families
                'is_planner': random.choice([True, False]) 
            }
        else: # Local
            return {
                'price_sensitivity': random.uniform(0.6, 0.9), # Knows the value
                'time_sensitivity': random.uniform(0.3, 0.6), # More patient
                'experience_interest': random.uniform(0.1, 0.6), # Might own gear already
                'group_size': random.choice([1, 2]),
                'is_planner': False 
            }

def generate_population(size):
    return [Person(i) for i in range(size)]