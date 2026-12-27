/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PartnerList } from "@point_of_sale/app/screens/partner_list/partner_list";
import { PosStore } from "@point_of_sale/app/services/pos_store";

const isPartnerAllowedForCashier = (pos, partner) => {
    if (!pos.config.enable_employee_customer_restriction) {
        return true;
    }
    const cashier = pos.accessRight?.loggedCashier || pos.accessRight?.cashier || null;
    if (!cashier?.id) {
        return true;
    }
    if (pos.config.employee_customer_manager_see_all && cashier._role === "manager") {
        return true;
    }
    const assignedEmployee = partner.pos_assigned_employee_id;
    const assignedEmployeeId = assignedEmployee?.id || assignedEmployee || false;
    if (!assignedEmployeeId) {
        return Boolean(pos.config.allow_unassigned_customers);
    }
    return Number(assignedEmployeeId) === Number(cashier.id);
};

patch(PartnerList.prototype, {
    get currentRestrictionCashier() {
        return this.pos.accessRight?.loggedCashier || this.pos.accessRight?.cashier || null;
    },

    get customerRestrictionEnabled() {
        return Boolean(this.pos.config.enable_employee_customer_restriction);
    },

    isPartnerAllowedForCashier(partner) {
        // Do not accidentally hide customers before employee login; POS - HR
        // normally prevents the cashier from reaching this screen at that time.
        return isPartnerAllowedForCashier(this.pos, partner);
    },

    getPartners(partners) {
        const allowedPartners = partners.filter((partner) =>
            this.isPartnerAllowedForCashier(partner)
        );
        return super.getPartners(allowedPartners);
    },

    async getNewPartners() {
        const cashier = this.currentRestrictionCashier;
        const context = cashier?.id ? { current_cashier_id: cashier.id } : {};
        const query = this.state.query;
        let domain = [];
        const offset = this.globalState.offsetBySearch[query] || 0;
        if (query) {
            const search_fields = this._getSearchFields(query);
            domain = [
                ...Array(search_fields.length - 1).fill("|"),
                ...search_fields.map((field) => [field, "ilike", query]),
            ];
        }
        try {
            this.state.loading = true;
            const modelDomain = { "res.partner": domain.length === 0 ? false : domain };
            const modelOffset = { "res.partner": offset };
            const modelLimit = { "res.partner": domain.length === 0 ? false : 100 };
            const result = await this.pos.data.loadRecordsFromPos(
                ["res.partner", "account.fiscal.position"],
                modelDomain,
                modelOffset,
                modelLimit,
                context,
                false
            );
            this.globalState.offsetBySearch[query] =
                offset + (modelLimit["res.partner"] || this.pos.config._limited_partner_count);
            const visiblePartners = result["res.partner"].filter((partner) =>
                this.isPartnerAllowedForCashier(partner)
            );
            for (const partner of visiblePartners) {
                if (!this.loadedPartnerIds.has(partner.id)) {
                    this.loadedPartnerIds.add(partner.id);
                    this.state.loadedPartners.push(partner);
                }
            }
            return visiblePartners;
        } catch (error) {
            console.warn("POS employee customer restriction: customer search failed", error);
            return [];
        } finally {
            this.state.loading = false;
        }
    },

    clickPartner(partner) {
        if (!this.isPartnerAllowedForCashier(partner)) {
            this.notification.add(
                "This customer is assigned to another employee.",
                { type: "warning" }
            );
            return;
        }
        return super.clickPartner(...arguments);
    },
});

// Barcode customer selection and other POS flows use this store method instead
// of PartnerList.clickPartner(), so guard that path as well.
patch(PosStore.prototype, {
    setPartnerToCurrentOrder(partner) {
        if (partner && !isPartnerAllowedForCashier(this, partner)) {
            this.notification.add(
                "This customer is assigned to another employee.",
                { type: "warning" }
            );
            return false;
        }
        return super.setPartnerToCurrentOrder(...arguments);
    },
});
