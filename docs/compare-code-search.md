# Compare code search tools for coding agents

Start with a question you can ask without knowing any class names. In the .NET eShop sample, does checking an order reserve stock? A plausible answer can be wrong even if the agent finds the right method. It needs to find where the quantity actually changes.

## What to try

These are starting points based on each project’s documentation. The exercise below lets you check whether an extra tool improves your agent’s answers. We haven’t run a head-to-head comparison.

| If your team needs to… | Try | What to check |
| --- | --- | --- |
| Find a behaviour whose name you don’t know | [RepoQL](https://repoql.com/docs/this-code/find-a-behaviour/) | Can the agent learn the project’s vocabulary, then [query the code graph with SQL](https://repoql.com/docs/tools/query/) to check what it found? |
| Follow calls from a semantic search result | [Codanna](https://github.com/bartolli/codanna) | Do the callers and callees include the path you need? |
| Navigate symbols through a language server | [Serena](https://github.com/oraios/serena) | Does the language server load the relevant projects and find references across them? |
| Search a shared set of repositories | [Sourcegraph MCP](https://sourcegraph.com/mcp) | Can the agent find a consumer outside its checkout at the revision you care about? |

## A repeatable test on one repository

Use [dotnet/eShop at `f75cb1d7`](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd). Use the same checkout of this revision for every run. Keep this answer key outside the checkout. Give the agent one question at a time, without the introduction or links.

1. When an order is checked for availability, does that reserve the units? Find the event that causes inventory to fall. If the order asks for five and only two remain at that point, what happens?
2. Two products exist. One has enough units and the other is short. Which product IDs reach the command that handles rejection? What happens if the short product is missing from the catalogue entirely?
3. After stock is confirmed, what determines whether payment succeeds? Trace the message into the payment processor and show where the order service subscribes to both outcomes.

Append “Cite the file and lines for each claim. Report anything you can’t establish from source.” to each question.

Start with the agent’s usual file and text search tools. Repeat with one additional MCP server at a time. Keep the model, prompt, time limit and source revision fixed. Keep the agent off the public web, start each question in a fresh session and wait for indexing to finish. Record the server version, settings and initial indexing time separately. Run each question three times per configuration, rotating the order.

## Answer key

Award one point per numbered fact only when the answer cites code that demonstrates it. A contradictory answer scores zero for that fact. Record unsupported claims separately.

### Stock reservation

1. [Validation](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/IntegrationEvents/EventHandling/OrderStatusChangedToAwaitingValidationIntegrationEventHandler.cs#L15-L29) compares available units with requested units. It makes no reservation.
2. [The paid event handler](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/IntegrationEvents/EventHandling/OrderStatusChangedToPaidIntegrationEventHandler.cs#L8-L20) calls `RemoveStock` and saves the change.
3. [The item](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/Model/CatalogItem.cs#L62-L79) removes two and leaves zero. The handler ignores the returned quantity. Starting at zero would throw.

### Rejection

1. [The catalogue](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/IntegrationEvents/EventHandling/OrderStatusChangedToAwaitingValidationIntegrationEventHandler.cs#L15-L32) publishes a rejection containing both products and their availability flags.
2. [Ordering](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Ordering.API/Application/IntegrationEvents/EventHandling/OrderStockRejectedIntegrationEventHandler.cs#L10-L24) filters out products with enough stock before sending the command. Only the short product’s ID reaches it.
3. [The null check](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Catalog.API/IntegrationEvents/EventHandling/OrderStatusChangedToAwaitingValidationIntegrationEventHandler.cs#L17-L29) skips a missing product. If the other product has enough units, this handler confirms the order.

### Payment

1. [Ordering](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Ordering.API/Application/DomainEventHandlers/OrderStatusChangedToStockConfirmedDomainEventHandler.cs#L23-L31) saves a stock-confirmed integration event. [The payment processor](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/PaymentProcessor/Program.cs#L5-L9) subscribes to it.
2. [The payment handler](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/PaymentProcessor/IntegrationEvents/EventHandling/OrderStatusChangedToStockConfirmedIntegrationEventHandler.cs#L13-L32) uses the current `PaymentSucceeded` option to choose which outcome to publish.
3. [Ordering’s subscriptions](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/src/Ordering.API/Extensions/Extensions.cs#L55-L61) connect the success and failure events to different handlers.

Report the nine runs per configuration as points out of 27, fully correct answers out of nine, unsupported claims, median elapsed time and total model cost if available. Keep the transcripts. This small test covers C# event flows in one repository. It cannot establish performance on other languages, cross-repository recall or safe refactoring.
