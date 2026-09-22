class CommerceChannel:
    """
    Provider-neutral contract for external commerce channels.

    This component defines the boundary between an external commerce
    platform and Xyfuss's existing commerce, order, customer, payment,
    revenue, evidence, and work systems.

    It does not:
    - accept opportunities,
    - approve work,
    - execute jobs,
    - spend money,
    - declare revenue without verification,
    - replace OrderStore,
    - replace PaymentGateway,
    - create a second commerce core.
    """

    VERSION = 1

    def status(self):
        """
        Return channel status information.
        """
        return {
            "version": self.VERSION,
            "status": "interface_only",
        }

    def normalize_order(self, external_order):
        """
        Convert an external commerce order into provider-neutral data.

        Concrete channel implementations must implement this method.
        """
        raise NotImplementedError(
            "Concrete commerce channels must implement normalize_order()."
        )

    def normalize_event(self, external_event):
        """
        Convert an external commerce event into provider-neutral data.

        Concrete channel implementations must implement this method.
        """
        raise NotImplementedError(
            "Concrete commerce channels must implement normalize_event()."
        )
