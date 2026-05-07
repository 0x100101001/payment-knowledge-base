REST APIs[Get Started with PayPal REST APIs](https://developer.paypal.com/api/rest/)[Authentication](https://developer.paypal.com/api/rest/authentication/)[Postman Guide](https://developer.paypal.com/api/rest/postman/)[Codespaces](https://developer.paypal.com/api/rest/codespaces/)[API requests](https://developer.paypal.com/api/rest/requests/)[API responses](https://developer.paypal.com/api/rest/responses/)Core Resources[Overview](https://developer.paypal.com/api/rest/current-resources/)
API Integration
Release Notes
Orders
Orders sdkV2
Payments
Payments sdkV2
Payment Method Tokens
Payment Method Tokens sdkV3
Add Tracking
Catalog Products
Currency Exchange
Disputes
Identity
Invoicing
Partner Referrals
Payment Experience
Payouts
Referenced Payouts
Subscriptions
Transaction Search
Webhooks Management
Webhooks[Overview](https://developer.paypal.com/api/rest/webhooks/)[Webhook event names](https://developer.paypal.com/api/rest/webhooks/event-names/)[Webhooks Events dashboard](https://developer.paypal.com/api/rest/webhooks/events-dashboard/)[Webhooks simulator](https://developer.paypal.com/api/rest/webhooks/simulator/)[Integration](https://developer.paypal.com/api/rest/webhooks/rest/)Go Live[Production Environment](https://developer.paypal.com/api/rest/production/)[PayPal Application Guidelines](https://developer.paypal.com/api/rest/reference/policies-and-guidelines/)[PayPal Security Guidelines](https://developer.paypal.com/api/rest/reference/info-security-guidelines/)[Rate Limiting Guidelines](https://developer.paypal.com/api/rest/reference/rate-limiting/)[Idempotency](https://developer.paypal.com/api/rest/reference/idempotency/)Troubleshooting[Agreement already cancelled](https://developer.paypal.com/api/rest/troubleshooting/rest_agreement_already_cancelled/)[Cannot pay self](https://developer.paypal.com/api/rest/troubleshooting/rest_cannot_pay_self/)[Currency mismatch](https://developer.paypal.com/api/rest/troubleshooting/rest_currency_mismatch/)[Duplicate transaction](https://developer.paypal.com/api/rest/troubleshooting/rest_duplicate_transaction/)[Merchant not enabled for reference transaction](https://developer.paypal.com/api/rest/troubleshooting/rest_merchant_not_enabled_for_reference_transaction/)[Validation error](https://developer.paypal.com/api/rest/troubleshooting/rest_unsupported_payee_currency/)[Not authorized](https://developer.paypal.com/api/rest/troubleshooting/rest_not_authorized/)[Resource not found](https://developer.paypal.com/api/rest/troubleshooting/rest_resource_not_found/)[Unprocessable entity](https://developer.paypal.com/api/rest/troubleshooting/rest_unprocessable_entity/)[Validation error](https://developer.paypal.com/api/rest/troubleshooting/rest_validation_error/)Reference[Currency Codes](https://developer.paypal.com/api/rest/reference/currency-codes/)[Country Codes](https://developer.paypal.com/api/rest/reference/country-codes/)[State & Province Codes](https://developer.paypal.com/api/rest/reference/state-codes/)[Locale codes](https://developer.paypal.com/api/rest/reference/locale-codes/)Deprecated Resources[Deprecated resources](https://developer.paypal.com/api/rest/deprecated-resources/)
Billing Agreements
Billing Plans
Invoicing v1
Partner Referrals v1
Payments v1


#  [](https://developer.paypal.com/api/rest/troubleshooting/rest_not_authorized/#link-notauthorized) Not authorized
Authorization failed due to insufficient permissions. The following issues may return from a `NOT_AUTHORIZED` error.
> Note: If an issue persists or if you have further questions, you can reach out to [paypal-techsupport.com](https://www.paypal-techsupport.com).
##  [](https://developer.paypal.com/api/rest/troubleshooting/rest_not_authorized/#link-payeeaccountnotverified) PAYEE_ACCOUNT_NOT_VERIFIED
Returns from the Payments v1 or Orders v2 APIs.  
| Cause  | 
  * Unverified PayPal account: The payee's PayPal account has not been verified, which is a requirement for processing transactions.
  * Account restrictions: The payee's account may have restrictions or limitations that prevent it from being verified.
  * Unverified email address: The payee has not verified their email address with PayPal, which is a necessary step for account verification.

 |  
| --- | --- |  
| Impact  | The payment is declined, and the payment is not processed. This can lead to delays in completing the purchase.  |  
| Resolution  | 
  * Verify PayPal account: The payee should verify their PayPal account in order to resolve this error. This typically involves confirming their email address, linking and confirming a bank account or credit card, and providing any required identification documents.
  * Check for account restrictions: Check the PayPal account for any restrictions or limitations that may prevent verification. The payee should resolve any outstanding issues or contact PayPal support for assistance.
  * Verify email address: The payee should verify their email address with PayPal. They should check their email for a verification message from PayPal and follow the instructions to confirm their email address.

 |  
##  [](https://developer.paypal.com/api/rest/troubleshooting/rest_not_authorized/#link-payeenotconsented) PAYEE_NOT_CONSENTED  
| Cause  | 
  * The PayPal merchant account making the API call does not have permission from the payee account to carry out a request.
  * A different account used credentials to make the API request on behalf of the payee. The payee account is not sending the request.
  * The payee account needs to grant permissions to the facilitator account.
  * The payee has not consented for the API caller to process this transaction. Your setup requires payee consent before processing.

 |  
| --- | --- |  
| Impact  | 
  * The facilitator account is not able to process payments for the payee account without receiving permissions from the payee. These attempts will fail until permissions are granted.
  * This leads to fewer customers completing PayPal transactions on the merchant website.

 |  
| Resolution  | 
  * The payee account is passed in the payee field within `“purchase_units”` object of the Orders API request body. Ensure that the correct values are passed, and the API caller account has received the correct set of permissions.
  * For [PayPal Complete Payments](https://developer.paypal.com/docs/api/partner-referrals/v1/) merchants, ensure the caller API account has consent to collect partner fees for the payee. Make sure to add `PARTNER_FEE` to the list of capabilities when taking the payee through the [sign-up flow](https://developer.paypal.com/docs/multiparty/seller-onboarding/before-payment/#generate-a-signup-link).
  * After adding permissions, retry the payment.
  * If permissions are already added, or if this has started happening for a large number of transactions, reach out to PayPal support.

 |  
##  [](https://developer.paypal.com/api/rest/troubleshooting/rest_not_authorized/#link-permissiondenied) PERMISSION_DENIED
Returns from the Payments v1 or Orders v2 APIs.  
| Cause  | The PayPal API returns this error when the credentials used to call the API do not have the necessary permissions to perform the requested operation or action. Common causes include:
  * Insufficient permissions: The PayPal account does not have the required permissions.
  * Invalid or expired credentials: OAuth access tokens are expired or invalid.
  * Restricted operations: Attempting actions not allowed for the account type. For example, a personal account tries to access business-level APIs.
  * Swapped credentials: Using sandbox credentials in a live environment or vice versa.

 |  
| --- | --- |  
| Impact  | The payment process is halted, preventing the customer from finalizing their purchase. This can lead to lost sales if the issue is not resolved promptly.  |  
| Resolution  | 
  * Verify resource ownership: Ensure the resource ID belongs to the PayPal account making the API call. If it belongs to another account, ensure the correct permissions and scopes are granted.
  * Check API credentials: Ensure the credentials are for the correct environment (sandbox or live), and are properly generated from the PayPal Developer Dashboard.
  * Verify OAuth scopes and permissions: Ensure the necessary scopes are requested when generating OAuth tokens.
  * Review account permissions: Access the PayPal Developer Dashboard to ensure the API credentials correspond to an account with appropriate privileges. Check the My Apps & Credentials page for details.
  * Renew authentication tokens: Regularly renew access tokens and ensure your application handles token expiration gracefully.
  * Use correct API endpoints: Ensure you are using the correct endpoints for the environment. For sandbox, use `https://api.sandbox.paypal.com`. For live, use `https://api.paypal.com`.
  * Check account type and feature availability: Ensure the PayPal account supports the requested API operations. Some features are only available on business accounts or specific integrations, for example, payouts.

 |  
[Reference](https://developer.paypal.com/reference)
[PayPal.com](https://www.paypal.com)
[Privacy](https://www.paypal.com/us/webapps/mpp/ua/privacy-full)
[Support](https://developer.paypal.com/docs/support)
[Legal](https://www.paypal.com/webapps/mpp/ua/legalhub-full)
[Contact](https://www.paypal.com/us/smarthelp/contact-us)
#### If you accept cookies, we'll use them to improve and customise your experience and enable our partners to show you personalised PayPal ads when you visit other sites. [Manage cookies and learn more](https://www.paypal.com/myaccount/privacy/cookiePrefs?locale=en_GB)
AcceptDecline
Close
