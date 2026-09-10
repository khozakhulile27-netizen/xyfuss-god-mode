class WorkOpportunitySearchProvider:
    """
    Provider-neutral interface for discovering public work opportunities.

    This component defines the contract between an external search provider
    and Xyfuss's existing opportunity-discovery pipeline.

    It does not:
    - accept contracts,
    - apply for work,
    - contact external parties,
    - spend money,
    - register opportunities,
    - execute jobs.
    """

    VERSION = 1

    def search(self, query, **kwargs):
        """
        Return structured public opportunity search results.

        Concrete providers must implement this method.
        """
        raise NotImplementedError(
            "Concrete search providers must implement search()."
        )

    def status(self):
        """
        Return provider status information.
        """
        return {
            "version": self.VERSION,
            "status": "interface_only",
        }
