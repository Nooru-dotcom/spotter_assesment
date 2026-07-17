from datetime import datetime, timedelta
import math

class DutyStatus:
    OFF_DUTY = "OFF_DUTY"
    SLEEPER_BERTH = "SLEEPER_BERTH"
    DRIVING = "DRIVING"
    ON_DUTY_ND = "ON_DUTY_ND"

class HOSSimulator:
    def __init__(self, start_time, initial_cycle_used_hrs=0.0):
        self.current_time = start_time
        
        # HOS Tracking
        self.driving_since_rest = 0.0      # max 11
        self.shift_elapsed_since_rest = 0.0 # max 14
        self.driving_since_break = 0.0     # max 8
        self.cycle_used_hrs = initial_cycle_used_hrs # max 70
        
        # Fuel tracking
        self.miles_since_fuel = 0.0        # max 1000
        
        # Schedule log: list of dicts {status, start_time, end_time, duration_hrs, description}
        self.schedule = []
        
        # Current status block
        self.current_status = None
        self.current_status_start = None
        self.current_status_duration = 0.0
        self.current_status_desc = ""

    def _commit_status(self):
        if self.current_status and self.current_status_duration > 0:
            self.schedule.append({
                "status": self.current_status,
                "start_time": self.current_status_start,
                "end_time": self.current_status_start + timedelta(hours=self.current_status_duration),
                "duration_hrs": self.current_status_duration,
                "description": self.current_status_desc
            })
            self.current_time = self.current_status_start + timedelta(hours=self.current_status_duration)

    def set_status(self, status, duration_hrs, description=""):
        if status == self.current_status and self.current_status_desc == description:
            self.current_status_duration += duration_hrs
        else:
            self._commit_status()
            self.current_status = status
            self.current_status_start = self.current_time
            self.current_status_duration = duration_hrs
            self.current_status_desc = description

    def advance_time(self, status, duration_hrs, description=""):
        # We need to break this duration_hrs into manageable chunks if it hits limits
        # However, for non-driving, we just apply it and update counters.
        
        # If it's a 34-hour restart (off duty for >= 34 hrs)
        if status in [DutyStatus.OFF_DUTY, DutyStatus.SLEEPER_BERTH] and duration_hrs >= 34:
            self.set_status(status, duration_hrs, description)
            self.cycle_used_hrs = 0.0
            self.driving_since_rest = 0.0
            self.shift_elapsed_since_rest = 0.0
            self.driving_since_break = 0.0
            return

        # If it's a 10-hour rest (off duty for >= 10 hrs)
        if status in [DutyStatus.OFF_DUTY, DutyStatus.SLEEPER_BERTH] and duration_hrs >= 10:
            self.set_status(status, duration_hrs, description)
            self.driving_since_rest = 0.0
            self.shift_elapsed_since_rest = 0.0
            self.driving_since_break = 0.0
            if status == DutyStatus.OFF_DUTY:
                # Still counts towards cycle? No, off duty does not add to cycle used.
                pass
            return
            
        # If it's a 30-min break (any non-driving status for >= 0.5 hrs)
        if status != DutyStatus.DRIVING and duration_hrs >= 0.5:
            self.driving_since_break = 0.0

        self.set_status(status, duration_hrs, description)
        
        if status in [DutyStatus.DRIVING, DutyStatus.ON_DUTY_ND]:
            self.cycle_used_hrs += duration_hrs
            self.shift_elapsed_since_rest += duration_hrs
        
        if status == DutyStatus.DRIVING:
            self.driving_since_rest += duration_hrs
            self.driving_since_break += duration_hrs
        elif status == DutyStatus.OFF_DUTY or status == DutyStatus.SLEEPER_BERTH:
            self.shift_elapsed_since_rest += duration_hrs # Shift clock keeps ticking during breaks < 10 hrs

    def simulate_driving(self, driving_hrs, miles):
        # We process driving in small chunks to precisely catch violations
        avg_speed = miles / driving_hrs if driving_hrs > 0 else 60.0
        remaining_hrs = driving_hrs
        
        while remaining_hrs > 0:
            # Check 70-hour rule
            if self.cycle_used_hrs >= 70:
                self.advance_time(DutyStatus.OFF_DUTY, 34.0, "34-hour restart")
                continue
                
            # Check 14-hour shift rule
            if self.shift_elapsed_since_rest >= 14:
                self.advance_time(DutyStatus.OFF_DUTY, 10.0, "10-hour rest (14h limit)")
                continue
                
            # Check 11-hour driving rule
            if self.driving_since_rest >= 11:
                self.advance_time(DutyStatus.OFF_DUTY, 10.0, "10-hour rest (11h limit)")
                continue
                
            # Check 8-hour break rule
            if self.driving_since_break >= 8:
                self.advance_time(DutyStatus.OFF_DUTY, 0.5, "30-minute break")
                continue
                
            # Check fuel rule
            if self.miles_since_fuel >= 1000:
                self.advance_time(DutyStatus.ON_DUTY_ND, 0.5, "Fueling")
                self.miles_since_fuel = 0.0
                continue
                
            # Determine max allowed driving time before a violation occurs
            time_to_70h = 70.0 - self.cycle_used_hrs
            time_to_14h = 14.0 - self.shift_elapsed_since_rest
            time_to_11h = 11.0 - self.driving_since_rest
            time_to_8h = 8.0 - self.driving_since_break
            
            # Miles to next 1000
            miles_to_fuel = 1000.0 - self.miles_since_fuel
            time_to_fuel = miles_to_fuel / avg_speed
            
            allowed_chunk = min(
                remaining_hrs,
                time_to_70h,
                time_to_14h,
                time_to_11h,
                time_to_8h,
                time_to_fuel
            )
            
            # Due to floating point precision, if allowed_chunk is <= 0, force a violation check in next loop
            if allowed_chunk <= 0.0001:
                # Just add a tiny amount to trigger the rules
                allowed_chunk = 0.001
                
            chunk = min(remaining_hrs, allowed_chunk)
            
            self.advance_time(DutyStatus.DRIVING, chunk, "Driving")
            self.miles_since_fuel += chunk * avg_speed
            remaining_hrs -= chunk

    def finalize(self):
        self._commit_status()
        return self.schedule

def generate_schedule(route_data, current_cycle_used_hrs=0.0):
    start_time = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
    sim = HOSSimulator(start_time, current_cycle_used_hrs)
    
    # route_data should contain 'legs'
    legs = route_data.get('legs', [])
    if len(legs) == 0:
        return sim.finalize()
        
    # Leg 1: Current to Pickup
    if len(legs) >= 1:
        leg1 = legs[0]
        miles1 = leg1['distance'] / 1609.34
        hrs1 = leg1['duration'] / 3600.0
        sim.simulate_driving(hrs1, miles1)
        sim.advance_time(DutyStatus.ON_DUTY_ND, 1.0, "Pickup")
        
    # Leg 2: Pickup to Dropoff
    if len(legs) >= 2:
        leg2 = legs[1]
        miles2 = leg2['distance'] / 1609.34
        hrs2 = leg2['duration'] / 3600.0
        sim.simulate_driving(hrs2, miles2)
        sim.advance_time(DutyStatus.ON_DUTY_ND, 1.0, "Dropoff")
        
    return sim.finalize()
