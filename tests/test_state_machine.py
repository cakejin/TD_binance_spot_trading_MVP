from state.enums import OrderStatus
from state.order_state_machine import OrderStateMachine


def test_valid_transition():
    machine = OrderStateMachine()
    assert machine.transition(OrderStatus.NEW.value, OrderStatus.ACK.value) == OrderStatus.ACK.value
