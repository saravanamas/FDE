interface InvoiceItem {
  description: string;
  quantity: number;
  unitPrice: number;
}

interface Invoice {
  invoiceNumber: string;
  customer: string;
  totalAmount: number;
  items: InvoiceItem[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function checkStringField(
  record: Record<string, unknown>,
  field: string,
  path: string,
  reasons: string[],
): void {
  if (!Object.prototype.hasOwnProperty.call(record, field)) {
    reasons.push(`${path} is required`);
  } else if (typeof record[field] !== "string") {
    reasons.push(`${path} must be a string`);
  }
}

function checkNumberField(
  record: Record<string, unknown>,
  field: string,
  path: string,
  reasons: string[],
): void {
  if (!Object.prototype.hasOwnProperty.call(record, field)) {
    reasons.push(`${path} is required`);
  } else if (typeof record[field] !== "number") {
    reasons.push(`${path} must be a number`);
  } else if (!Number.isFinite(record[field])) {
    reasons.push(`${path} must be finite`);
  }
}

function isInvoice(value: unknown, reasons: string[]): value is Invoice {
  if (!isRecord(value)) {
    reasons.push("record must be an object");
    return false;
  }

  checkStringField(value, "invoiceNumber", "invoiceNumber", reasons);
  checkStringField(value, "customer", "customer", reasons);
  checkNumberField(value, "totalAmount", "totalAmount", reasons);

  if (!Object.prototype.hasOwnProperty.call(value, "items")) {
    reasons.push("items is required");
  } else if (!Array.isArray(value.items)) {
    reasons.push("items must be an array");
  } else {
    value.items.forEach((item: unknown, index: number) => {
      const itemPath = `items[${index}]`;
      if (!isRecord(item)) {
        reasons.push(`${itemPath} must be an object`);
        return;
      }

      checkStringField(item, "description", `${itemPath}.description`, reasons);
      checkNumberField(item, "quantity", `${itemPath}.quantity`, reasons);
      checkNumberField(item, "unitPrice", `${itemPath}.unitPrice`, reasons);
    });
  }

  return reasons.length === 0;
}

const sampleRecords: unknown[] = [
  {
    invoiceNumber: "INV-201",
    customer: "Northwind Ltd",
    totalAmount: 125,
    items: [
      { description: "Keyboard", quantity: 2, unitPrice: 40 },
      { description: "Mouse", quantity: 3, unitPrice: 15 },
    ],
  },
  {
    invoiceNumber: "INV-202",
    customer: "Contoso",
    totalAmount: 240,
    items: [{ description: "Monitor", quantity: 1, unitPrice: 240 }],
  },
  {
    invoiceNumber: "INV-203",
    customer: "Fabrikam",
    totalAmount: 89.5,
    items: [{ description: "Headset", quantity: 1, unitPrice: 89.5 }],
  },
  {
    invoiceNumber: "INV-204",
    totalAmount: 60,
    items: [{ description: "Webcam", quantity: 2, unitPrice: 30 }],
  },
  {
    invoiceNumber: "INV-205",
    customer: "Adventure Works",
    totalAmount: "150",
    items: [{ description: "Dock", quantity: 1, unitPrice: 150 }],
  },
  {
    invoiceNumber: "INV-206",
    customer: "Tailspin Toys",
    totalAmount: 75,
    items: [
      { description: "Cable", quantity: 1, unitPrice: 25 },
      { description: "Adapter", quantity: "2", unitPrice: 25 },
    ],
  },
];

const validInvoices: Invoice[] = [];
const rejectedRecords: { record: unknown; reasons: string[] }[] = [];

sampleRecords.forEach((record) => {
  const reasons: string[] = [];
  if (isInvoice(record, reasons)) {
    validInvoices.push(record);
  } else {
    rejectedRecords.push({ record, reasons });
  }
});

console.log("Valid invoices:");
for (const invoice of validInvoices) {
  console.log(JSON.stringify(invoice, null, 2));
}

console.log("\nRejected records:");
for (const [index, rejected] of rejectedRecords.entries()) {
  console.log(`Record ${index + 1}: ${JSON.stringify(rejected.record)}`);
  for (const reason of rejected.reasons) {
    console.log(`  - ${reason}`);
  }
}