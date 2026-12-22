declare const process: {
  argv: string[];
  exitCode?: number;
};

interface Invoice {
  invoice_id: number;
  amount: number;
  vendor: string;
  status: string;
}

function isInvoice(value: unknown): value is Invoice {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const invoice = value as Record<string, unknown>;
  return (
    typeof invoice.invoice_id === "number" &&
    Number.isInteger(invoice.invoice_id) &&
    typeof invoice.amount === "number" &&
    Number.isFinite(invoice.amount) &&
    typeof invoice.vendor === "string" &&
    typeof invoice.status === "string"
  );
}

async function fetchInvoices(): Promise<Invoice[]> {
  const apiUrl = "http://127.0.0.1:8765/invoices";
  let response: Response;
  try {
    response = await fetch(apiUrl);
  } catch (error) {
    const cause = error instanceof Error ? error.cause : undefined;
    const reason =
      cause instanceof AggregateError
        ? cause.errors
            .map((item) => (item instanceof Error ? item.message : String(item)))
            .join("; ")
        : cause instanceof Error
          ? cause.message
          : undefined;
    throw new Error(
      `Cannot connect to ${apiUrl}. Make sure the invoice API is running ` +
        `on port 8765.${reason ? ` ${reason}` : ""}`,
      { cause: error },
    );
  }

  if (!response.ok) {
    throw new Error(`Invoice API returned HTTP ${response.status}`);
  }

  const payload: unknown = await response.json();
  if (!Array.isArray(payload) || !payload.every(isInvoice)) {
    throw new Error("Invoice API returned data in an unexpected format");
  }

  return payload;
}

function printReport(invoices: Invoice[]): void {
  const totalRevenue = invoices.reduce(
    (total, invoice) => total + invoice.amount,
    0,
  );
  const highestValueInvoice = invoices.reduce<Invoice | undefined>(
    (highest, invoice) =>
      highest === undefined || invoice.amount > highest.amount
        ? invoice
        : highest,
    undefined,
  );
  const customers = [...new Set(invoices.map((invoice) => invoice.vendor))];
  const invoicesByCustomer = new Map<string, Invoice[]>();

  for (const invoice of invoices) {
    const customerInvoices = invoicesByCustomer.get(invoice.vendor) ?? [];
    customerInvoices.push(invoice);
    invoicesByCustomer.set(invoice.vendor, customerInvoices);
  }

  console.log(`Total invoices: ${invoices.length}`);
  console.log(`Total revenue: ${totalRevenue.toFixed(2)}`);
  if (highestValueInvoice) {
    console.log(
      `Highest-value invoice: #${highestValueInvoice.invoice_id} - ` +
        `${highestValueInvoice.vendor} (${highestValueInvoice.amount.toFixed(2)})`,
    );
  } else {
    console.log("Highest-value invoice: none");
  }

  console.log(`Customers: ${customers.length > 0 ? customers.join(", ") : "none"}`);
  console.log("Invoices by customer:");
  if (invoicesByCustomer.size === 0) {
    console.log("  none");
  } else {
    for (const [customer, customerInvoices] of invoicesByCustomer) {
      console.log(`  ${customer}:`);
      for (const invoice of customerInvoices) {
        console.log(
          `    #${invoice.invoice_id} - ${invoice.amount.toFixed(2)} (${invoice.status})`,
        );
      }
    }
  }
}

function printInvoiceLookup(
  invoices: Invoice[],
  invoiceNumber: string | undefined,
): void {
  if (invoiceNumber === undefined) {
    console.log(
      "\nTo look up an invoice, pass its number: " +
        "node --experimental-strip-types 1.ts <invoice_number>",
    );
    return;
  }

  const invoice = invoices.find(
    (candidate) => String(candidate.invoice_id) === invoiceNumber,
  );
  if (invoice === undefined) {
    console.log(`\nInvoice #${invoiceNumber} was not found.`);
    return;
  }

  console.log(
    `\nInvoice #${invoice.invoice_id}: ${invoice.vendor}, ` +
      `amount ${invoice.amount.toFixed(2)}, status ${invoice.status}`,
  );
}

async function main(): Promise<void> {
  const invoices = await fetchInvoices();
  printReport(invoices);
  printInvoiceLookup(invoices, process.argv[2]);
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`Unable to create invoice report: ${message}`);
  process.exitCode = 1;
});